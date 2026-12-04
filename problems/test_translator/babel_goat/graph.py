"""Keep released container identities while exchanging mutable runtime state."""
from collections import deque

from .values import decode_value, encode_value


def containers(value, seen=None):
    seen = set() if seen is None else seen
    if not isinstance(value, (list, tuple, deque, set, frozenset, dict)) or id(value) in seen:
        return
    seen.add(id(value))
    yield value
    children = [item for pair in value.items() for item in pair] if isinstance(value, dict) else value
    for child in children:
        yield from containers(child, seen)


def remap_wire(value, identities):
    if isinstance(value, dict):
        if value.get('t') == 'ref':
            value['v'] = identities[value['v']]
        elif 't' in value and 'id' in value:
            value['id'] = identities[value['id']]
        for item in value.values():
            remap_wire(item, identities)
    elif isinstance(value, list):
        for item in value:
            remap_wire(item, identities)


class GraphCodec:
    def __init__(self):
        self.objects = {}
        self.identities = {}
        self.next_id = 0

    def encode(self, value):
        memo = {}
        wire = encode_value(value, memo)
        mapping = {}
        for item in containers(value):
            native = id(item)
            if native not in self.identities:
                self.identities[native] = self.next_id
                self.objects[self.next_id] = item
                self.next_id += 1
            mapping[memo[native]] = self.identities[native]
        remap_wire(wire, mapping)
        return wire

    def decode(self, wire):
        received = {}
        value = decode_value(wire, received)
        by_native = {id(item): identity for identity, item in received.items()}
        restored = {}

        def restore(item):
            native = id(item)
            if native not in by_native:
                return item
            if native in restored:
                return restored[native]
            identity = by_native[native]
            existing = self.objects.get(identity)
            mutable = isinstance(item, (list, dict, set, deque))
            target = existing if mutable and type(existing) is type(item) else item
            restored[native] = target
            if isinstance(item, dict):
                entries = [(restore(key), restore(child)) for key, child in item.items()]
                target.clear()
                target.update(entries)
                if hasattr(item, 'default_factory'):
                    target.default_factory = item.default_factory
            elif isinstance(item, (list, deque)):
                entries = [restore(child) for child in item]
                target.clear()
                target.extend(entries)
            elif isinstance(item, set):
                entries = [restore(child) for child in item]
                target.clear()
                target.update(entries)
            elif isinstance(item, (tuple, frozenset)):
                target = type(item)(restore(child) for child in item)
                # Retain immutable identity when all component references are unchanged.
                if type(existing) is type(item) and len(existing) == len(target) and all(a is b for a, b in zip(existing, target)):
                    target = existing
                restored[native] = target
            if existing is not None and existing is not target:
                self.identities.pop(id(existing), None)
            self.objects[identity] = target
            self.identities[id(target)] = identity
            self.next_id = max(self.next_id, identity + 1)
            return target
        return restore(value)
