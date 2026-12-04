"""One comparison authority for tagged observations from all real runtimes."""
from collections import Counter, deque
from decimal import Decimal
from fractions import Fraction
import math
import re

from .values import decode_value
from .expressions import evaluate_expression

NUMERIC = (bool, int, float, Decimal)
SEQUENCE = (list, tuple, deque)


def numeric_close(actual, expected, policy):
    if not isinstance(actual, NUMERIC) or not isinstance(expected, NUMERIC):
        return False
    absolute = decode_value(policy["abs"]) if isinstance(policy["abs"], dict) else policy["abs"]
    relative = decode_value(policy["rel"]) if isinstance(policy["rel"], dict) else policy["rel"]
    kind = policy.get("kind", "default")
    if kind == "isclose":
        return math.isclose(actual, expected, abs_tol=absolute, rel_tol=relative)
    if kind == "absolute":
        distance = abs(actual - expected)
        return distance < absolute if policy.get("strict", False) else distance <= absolute
    if isinstance(actual, Decimal) or isinstance(expected, Decimal):
        # General Decimal equality keeps full precision, including mixed numeric values.
        if actual == expected:
            return True
        finite = lambda value: value.is_finite() if isinstance(value, Decimal) else math.isfinite(value) if isinstance(value, float) else True
        if not finite(actual) or not finite(expected):
            return False
        if math.isinf(absolute):
            return True
        return abs(Fraction(actual) - Fraction(expected)) <= Fraction(absolute)
    return math.isclose(actual, expected, abs_tol=absolute, rel_tol=relative)


def unordered_equal(actual, expected, policy):
    if len(actual) != len(expected):
        return False
    left, right = list(actual), list(expected)
    edges = [[index for index, candidate in enumerate(right) if deep_equal(value, candidate, policy)] for value in left]
    assigned = {}

    def augment(index, visited):
        for candidate in edges[index]:
            if candidate in visited:
                continue
            visited.add(candidate)
            if candidate not in assigned or augment(assigned[candidate], visited):
                assigned[candidate] = index
                return True
        return False

    return all(augment(index, set()) for index in range(len(left)))


def deep_equal(actual, expected, policy):
    if isinstance(expected, NUMERIC):
        if not isinstance(actual, NUMERIC):
            return False
        if isinstance(actual, (float, Decimal)) or isinstance(expected, (float, Decimal)):
            return numeric_close(actual, expected, policy)
        return actual == expected
    if isinstance(expected, SEQUENCE):
        return (isinstance(actual, SEQUENCE) and len(actual) == len(expected)
                and all(deep_equal(a, b, policy) for a, b in zip(actual, expected)))
    if isinstance(expected, (set, frozenset)):
        return isinstance(actual, (set, frozenset)) and unordered_equal(actual, expected, policy)
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            return False
        if isinstance(expected, Counter):
            return all(deep_equal(actual.get(key, 0), expected.get(key, 0), policy) for key in actual.keys() | expected.keys())
        return actual.keys() == expected.keys() and all(deep_equal(actual[key], value, policy) for key, value in expected.items())
    return type(actual) is type(expected) and actual == expected


def exception_matches(error, expectation):
    if not isinstance(error, dict):
        return False
    expected_types = expectation.get("types", ["Exception"])
    names = error.get("types", [])
    if not any(name in ("Exception", "BaseException") or name in names for name in expected_types):
        return False
    message = error.get("message", "")
    if not isinstance(message, str):
        return False
    for rule in expectation.get("messages", []):
        if rule["op"] == "contains" and rule["value"] not in message:
            return False
        if rule["op"] == "eq" and message != rule["value"]:
            return False
        if rule["op"] == "ne" and message == rule["value"]:
            return False
        if rule["op"] == "regex" and re.search(rule["value"], message, rule.get("flags", 0)) is None:
            return False
    return True


def evaluate_case(case, observation, tolerance):
    try:
        if not all(observation.get(name) == text for name, text in case["streams"].items()):
            return False
        if observation.get("inspection_error"):
            return False
        error = observation.get("exception")
        operation = case["op"]
        if operation == "mutation":
            return observation.get("mutation_passed") is True
        if operation == "loop":
            return case["loop_passed"] is True and observation.get("loop_executed") is True
        policy = case.get("tolerance", {"abs": tolerance, "rel": 0.0, "strict": False})
        equal_values = lambda left, right: deep_equal(left, right, policy)
        if operation == "raises":
            if error is None and case.get("raise_expression"):
                try:
                    evaluate_expression(case, decode_value(observation["value"]), equal_values)
                except Exception as exc:
                    error = {"types": [kind.__name__ for kind in type(exc).__mro__], "message": str(exc)}
            return exception_matches(error, case.get("exception", {}))
        if error is not None:
            return False
        if operation in ("truthy", "falsey"):
            truth = observation.get("truth")
            return truth is (operation == "truthy")
        if operation == "expression" and "expression_passed" in observation:
            return observation["expression_passed"] is True
        actual = decode_value(observation["value"])
        if operation == "expression":
            return bool(evaluate_expression(case, actual, equal_values))
        expected = decode_value(case["expected"])
        policy = case.get("tolerance", {"abs": tolerance, "rel": 0.0, "strict": False})
        equal = numeric_close(actual, expected, policy) if operation in ("close", "not_close") else deep_equal(actual, expected, policy)
        return not equal if operation in ("ne", "not_close") else equal
    except (ValueError, TypeError, KeyError, ArithmeticError, re.error, RecursionError, IndexError, AttributeError):
        return False


def interpret_progress(cases, progress, tolerance):
    """Keep legacy outcome-only progress readable; new runners emit observations."""
    if not isinstance(progress, dict) or "observations" not in progress:
        return progress
    observations = progress["observations"]
    if not isinstance(observations, list):
        return None
    by_id = {case["id"]: case for case in cases}
    seen = set()
    result = {"passed": [], "failed": [], "complete": progress.get("complete") is True}
    observed_by_id = {item.get("id"): item for item in observations if isinstance(item, dict) and isinstance(item.get("id"), str)}
    for observation in observations:
        if not isinstance(observation, dict):
            return None
        identity = observation.get("id")
        if not isinstance(identity, str) or identity not in by_id or identity in seen:
            return None
        seen.add(identity)
        case = by_id[identity]
        if case["op"] == "loop" and case["streams"]:
            members = [observed_by_id.get(member) for member in case["members"]]
            observation = {**observation, "inspection_error": any(member is None for member in members)}
            unique = {}
            for member in members:
                if member is not None:
                    unique.setdefault(member.get("invocation_id", member["id"]), member)
            for stream in ("stdout", "stderr"):
                observation[stream] = "".join(member.get(stream, "") for member in unique.values())
        passed = evaluate_case(case, observation, tolerance)
        result["passed" if passed else "failed"].append(identity)
    return result
