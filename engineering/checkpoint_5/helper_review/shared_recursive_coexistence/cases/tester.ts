#!/usr/bin/env node
// BABEL_GOAT_CONFIG {"version":1,"entrypoint":"bump","language":"typescript"}
/* Generated JavaScript / TypeScript runtime. No export convention is required. */
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const nodeModule = require('node:module');
const { pathToFileURL, fileURLToPath } = require('node:url');
const CONFIG = {"version":1,"entrypoint":"bump","language":"typescript"};
const DEFAULT_CASES = [{"op":"mutation","call_name":"bump","streams":{},"id":"nested/check.py:5"},{"op":"mutation","call_name":"bump","streams":{},"id":"nested/check.py:7"},{"op":"mutation","call_name":"bump","streams":{},"id":"nested/check.py:9"},{"op":"loop","loop_passed":true,"streams":{"stdout":"tick\ntick\n"},"iterations":2,"id":"nested/check.py:11","members":["nested/check.py:13:0","nested/check.py:14:0","nested/check.py:13:1","nested/check.py:14:1"]},{"op":"mutation","call_name":"bump","streams":{},"id":"nested/check.py:13:0"},{"op":"mutation","call_name":"bump","streams":{},"id":"nested/check.py:14:0"},{"op":"mutation","call_name":"bump","streams":{},"id":"nested/check.py:13:1"},{"op":"mutation","call_name":"bump","streams":{},"id":"nested/check.py:14:1"},{"op":"mutation","call_name":"bump","streams":{},"id":"other/check.py:3"}];

const VALUE_KIND = Symbol('babel.value.kind');
class DecimalValue extends Number {
  constructor(text) { super(Number(text)); this.decimalText = text; }
}

const VALUE_META = Symbol('babel.value.meta');

function decode(value, memo = new Map(), reuse = false) {
  switch (value.t) {
    case 'none': return null;
    case 'bool': case 'str': return value.v;
    case 'int': {
      const integer = BigInt(value.v);
      return integer <= BigInt(Number.MAX_SAFE_INTEGER) && integer >= BigInt(Number.MIN_SAFE_INTEGER)
        ? Number(integer) : integer;
    }
    case 'float': return value.v === 'inf' ? Infinity : value.v === '-inf' ? -Infinity : Number(value.v);
    case 'decimal': return new DecimalValue(value.v);
    case 'ref': {
      if (!memo.has(value.v)) throw new Error('unknown value reference');
      return memo.get(value.v);
    }
    case 'list': case 'tuple': case 'deque': {
      const result = reuse && memo.has(value.id) ? memo.get(value.id) : [];
      result.length = 0;
      if (value.id !== undefined) memo.set(value.id, result);
      for (const item of value.v) result.push(decode(item, memo, reuse));
      if (!result[VALUE_KIND]) Object.defineProperty(result, VALUE_KIND, {value: value.t});
      if (!result[VALUE_META]) Object.defineProperty(result, VALUE_META, {value: {maxlen: value.maxlen}});
      return result;
    }
    case 'set': case 'frozenset': {
      const result = reuse && memo.has(value.id) ? memo.get(value.id) : new Set();
      result.clear();
      if (value.id !== undefined) memo.set(value.id, result);
      for (const item of value.v) result.add(decode(item, memo, reuse));
      if (!result[VALUE_KIND]) Object.defineProperty(result, VALUE_KIND, {value: value.t});
      return result;
    }
    case 'dict': case 'counter': case 'defaultdict': {
      const stringKeys = value.v.every(([key]) => typeof key === 'string');
      const object = reuse && memo.has(value.id) ? memo.get(value.id) : stringKeys ? {} : new Map();
      if (object instanceof Map) object.clear();
      else for (const key of Object.keys(object)) delete object[key];
      if (value.id !== undefined) memo.set(value.id, object);
      for (const [key, item] of value.v) {
        if (!(object instanceof Map)) Object.defineProperty(object, key, {value: decode(item, memo, reuse), enumerable: true, writable: true, configurable: true});
        else object.set(typeof key === 'string' ? key : decode(key, memo, reuse), decode(item, memo, reuse));
      }
      if (!object[VALUE_KIND]) Object.defineProperty(object, VALUE_KIND, {value: value.t});
      if (!object[VALUE_META]) Object.defineProperty(object, VALUE_META, {value: {factory: value.factory}});
      return object;
    }
    default: throw new Error('unsupported encoded value');
  }
}

function encode(value, hashable = false, memo = new Map(), identities = null) {
  if (value === null) return {t: 'none'};
  if (typeof value === 'boolean') return {t: 'bool', v: value};
  if (typeof value === 'string') return {t: 'str', v: value};
  if (typeof value === 'bigint') return {t: 'int', v: String(value)};
  if (typeof value === 'number') return {t: Number.isSafeInteger(value) ? 'int' : 'float', v: String(value)};
  if (value instanceof DecimalValue) return {t: 'decimal', v: value.decimalText};
  if (value === undefined || typeof value === 'function' || typeof value === 'symbol') return {t: 'opaque'};
  if (memo.has(value)) return {t: 'ref', v: memo.get(value)};
  let identity = memo.size;
  if (identities !== null) {
    if (!identities.has(value)) identities.set(value, identities.next++);
    identity = identities.get(value);
  }
  memo.set(value, identity);
  const tag = Object.prototype.toString.call(value);
  if (Array.isArray(value)) {
    const kind = hashable ? 'tuple' : value[VALUE_KIND] || 'list';
    const result = {t: kind, id: identity, v: value.map(item => encode(item, hashable, memo, identities))};
    if (kind === 'deque') result.maxlen = value[VALUE_META]?.maxlen ?? null;
    return result;
  }
  if (tag === '[object Set]') return {t: hashable ? 'frozenset' : value[VALUE_KIND] || 'set',
    id: identity, v: [...value].map(item => encode(item, true, memo, identities))};
  const kind = value[VALUE_KIND] || 'dict';
  const entries = tag === '[object Map]' ? [...value].map(([key, item]) =>
    [typeof key === 'string' ? key : encode(key, true, memo, identities), encode(item, false, memo, identities)])
    : Object.keys(value).map(key => [key, encode(value[key], false, memo, identities)]);
  const result = {t: kind, id: identity, v: entries};
  if (kind === 'defaultdict') result.factory = value[VALUE_META]?.factory ?? null;
  return result;
}

function truthy(value) {
  if (value === null || value === undefined) return false;
  if (value instanceof DecimalValue) return Number(value) !== 0;
  const tag = Object.prototype.toString.call(value);
  if (tag === '[object Set]' || tag === '[object Map]') return value.size !== 0;
  if (typeof value === 'boolean') return value;
  if (typeof value === 'number' || typeof value === 'bigint') return value != 0;
  if (typeof value === 'string' || Array.isArray(value)) return value.length !== 0;
  if (typeof value === 'object') return Object.keys(value).length !== 0;
  return true;
}

async function captureStreams(operation) {
  const buffers = {stdout: [], stderr: []};
  const originals = [process.stdout.write, process.stderr.write, fs.writeSync];
  const write = stream => function(chunk, encoding, callback) {
    const codec = typeof encoding === 'string' ? encoding : 'utf8';
    buffers[stream].push(Buffer.isBuffer(chunk) ? Buffer.from(chunk) : Buffer.from(String(chunk), codec));
    const done = typeof encoding === 'function' ? encoding : callback;
    if (typeof done === 'function') queueMicrotask(done);
    return true;
  };
  process.stdout.write = write('stdout');
  process.stderr.write = write('stderr');
  fs.writeSync = function(fd, data, offset, length, position) {
    if (fd !== 1 && fd !== 2) return originals[2].apply(fs, arguments);
    let chunk;
    if (typeof data === 'string') {
      chunk = Buffer.from(data, typeof length === 'string' ? length : 'utf8');
    } else {
      const start = typeof offset === 'number' ? offset : 0;
      chunk = Buffer.from(data).subarray(start, start + (typeof length === 'number' ? length : data.byteLength - start));
    }
    buffers[fd === 1 ? 'stdout' : 'stderr'].push(Buffer.from(chunk));
    return chunk.byteLength;
  };
  let value;
  let error;
  let raised = false;
  try {
    value = await operation();
  } catch (caught) {
    error = caught;
    raised = true;
  } finally {
    [process.stdout.write, process.stderr.write, fs.writeSync] = originals;
  }
  return {value, error, raised, stdout: Buffer.concat(buffers.stdout).toString('utf8'),
          stderr: Buffer.concat(buffers.stderr).toString('utf8')};
}

function sourceCode(filename) {
  const source = fs.readFileSync(filename, 'utf8');
  if (filename.endsWith('.ts') || (filename === process.argv[2] && CONFIG.language === 'typescript')) {
    return nodeModule.stripTypeScriptTypes(source, {mode: 'transform', sourceUrl: filename});
  }
  return source;
}

function candidateNames(source, entrypoint) {
  const names = new Set([entrypoint.split('.')[0]]);
  const declarations = /\b(?:class|function|const|let|var)\s+([$_\p{ID_Start}][$_\u200c\u200d\p{ID_Continue}]*)/gu;
  for (const match of source.matchAll(declarations)) names.add(match[1]);
  return [...names].filter(name => {
    try {
      // Candidate text is not proof of a binding. Reject words that cannot be names.
      new vm.Script('"use strict"; let ' + name + ';');
      return name !== 'await';
    } catch (_) {
      return false;
    }
  });
}

async function loadSolution(filename) {
  const source = sourceCode(filename);
  const names = candidateNames(source, CONFIG.entrypoint);
  let bindings = {};
  const capture = values => { bindings = values; };
  const expression = '{' + names.map(name => '[' + JSON.stringify(name) + ']: (typeof ' + name +
    ' === "undefined" ? undefined : ' + name + ')').join(',') + '}';
  const sandbox = {console, process, Buffer, setTimeout, clearTimeout, setInterval, clearInterval,
    setImmediate, clearImmediate, queueMicrotask, URL, URLSearchParams, TextEncoder, TextDecoder,
    __BABEL_CAPTURE__: capture};
  sandbox.global = sandbox;
  const context = vm.createContext(sandbox);
  const ambient = Object.create(null);
  for (const name of names) {
    ambient[name] = vm.runInContext('typeof ' + name + ' === "undefined" ? undefined : ' + name, context);
  }
  let wrapper;
  try {
    wrapper = new vm.Script('(function(exports,require,module,__filename,__dirname,__BABEL_CAPTURE__){\n' +
      source + '\n;__BABEL_CAPTURE__(' + expression + ');\n})', {filename});
  } catch (error) {
    if (!(error instanceof SyntaxError)) throw error;
  }
  if (wrapper) {
    const module = {exports: {}};
    wrapper.runInContext(context)(module.exports, nodeModule.createRequire(filename), module,
      filename, path.dirname(filename), capture);
    return {bindings, exported: module.exports, ambient};
  }
  const modules = new Map();
  function fileModule(file, root = false) {
    const url = pathToFileURL(file).href;
    if (modules.has(url)) return modules.get(url);
    const code = root ? source + '\n;globalThis.__BABEL_CAPTURE__(' + expression + ');' : sourceCode(file);
    const module = new vm.SourceTextModule(code, {context, identifier: url,
      initializeImportMeta(meta) { meta.url = url; },
      importModuleDynamically: specifier => import(nodeModule.createRequire(file).resolve(specifier))});
    modules.set(url, module);
    return module;
  }
  const root = fileModule(filename, true);
  await root.link(async (specifier, referencing) => {
    if (specifier.startsWith('.') || specifier.startsWith('/') || specifier.startsWith('file:')) {
      const file = fileURLToPath(new URL(specifier, referencing.identifier));
      return fileModule(file);
    }
    const imported = await import(specifier);
    const names = Object.keys(imported);
    return new vm.SyntheticModule(names, function() {
      for (const name of names) this.setExport(name, imported[name]);
    }, {context, identifier: specifier});
  });
  await root.evaluate();
  return {bindings, exported: root.namespace, ambient};
}

function suppliedMethod(candidate, name) {
  for (let owner = candidate; owner != null; owner = Object.getPrototypeOf(owner)) {
    if (owner !== candidate && Object.getPrototypeOf(owner) === null) break;
    if (owner !== candidate && typeof owner === 'function' &&
        !Object.prototype.hasOwnProperty.call(owner, 'prototype')) break;
    if (Object.prototype.hasOwnProperty.call(owner, name)) {
      return typeof candidate[name] === 'function' ? candidate[name] : null;
    }
  }
  return null;
}

function bindMethod(candidate, name) {
  if (candidate == null || !['function', 'object'].includes(typeof candidate)) return null;
  const member = suppliedMethod(candidate, name);
  if (member) return member.bind(candidate);
  if (typeof candidate === 'function' && candidate.prototype && suppliedMethod(candidate.prototype, name)) {
    const instance = new candidate();
    return instance[name].bind(instance);
  }
  return null;
}

function resolveCallable(loaded, entrypoint) {
  const {bindings, exported, ambient} = loaded;
  const parts = entrypoint.split('.');
  if (parts.length > 1) {
    let owner = bindings[parts[0]] ?? exported[parts[0]];
    for (const part of parts.slice(1, -1)) owner = owner[part];
    const method = bindMethod(owner, parts.at(-1));
    if (method) return method;
  }
  if (typeof bindings[entrypoint] === 'function' && bindings[entrypoint] !== ambient[entrypoint]) return bindings[entrypoint];
  if (exported && Object.prototype.hasOwnProperty.call(exported, entrypoint) &&
      typeof exported[entrypoint] === 'function') return exported[entrypoint].bind(exported);
  const candidates = [...Object.entries(bindings).filter(([name, value]) => typeof value === 'function' && value !== ambient[name])
    .map(([, value]) => value), exported];
  if (exported && (typeof exported === 'object' || typeof exported === 'function')) candidates.push(...Object.values(exported));
  for (const candidate of candidates) {
    const method = bindMethod(candidate, entrypoint);
    if (method) return method;
  }
  if (typeof exported === 'function') return exported;
  if (exported && typeof exported.default === 'function') return exported.default;
  throw new Error('no callable found for entrypoint ' + entrypoint);
}

function exceptionInfo(error) {
  const names = new Set();
  if (error && typeof error.name === 'string') names.add(error.name);
  for (let owner = error; owner != null && (typeof owner === 'object' || typeof owner === 'function'); owner = Object.getPrototypeOf(owner)) {
    if (owner.constructor && typeof owner.constructor.name === 'string') names.add(owner.constructor.name);
  }
  return {types: [...names], message: error && error.message !== undefined ? String(error.message) : String(error)};
}

async function observe(test, callable, graph = null) {
  if (test.op === 'loop') return {id: test.id, loop_executed: true, stdout: '', stderr: ''};
  const argumentMemo = new Map();
  const context = test.context ? decode(test.context, graph.objects, true) : null;
  const args = context ? context.args : test.args.map(value => decode(value, argumentMemo));
  const captured = await captureStreams(() => callable(...args));
  const observation = {id: test.id, exception: captured.raised ? exceptionInfo(captured.error) : null,
    stdout: captured.stdout, stderr: captured.stderr, truth: false};
  if (!captured.raised) {
    if (test.op === 'truthy' || test.op === 'falsey') {
      try { observation.truth = truthy(captured.value); }
      catch (_) { observation.inspection_error = true; }
    } else if (test.op !== 'mutation' && (test.op !== 'raises' || test.raise_expression)) {
      try { observation.value = encode(captured.value); }
      catch (_) { observation.value = {t: 'opaque'}; }
    }
  }
  if (context) {
    try {
      if (!captured.raised && test.assign_result) context.result = captured.value === undefined ? null : captured.value;
      for (const [identity, value] of graph.objects) {
        graph.identities.set(value, identity);
        graph.identities.next = Math.max(graph.identities.next, identity + 1);
      }
      observation.context = encode(context, false, new Map(), graph.identities);
      for (const [value, identity] of graph.identities) graph.objects.set(identity, value);
    } catch (_) { observation.inspection_error = true; }
  }
  return observation;
}

function persist(filename, progress) {
  fs.writeFileSync(filename + '.tmp', JSON.stringify(progress));
  fs.renameSync(filename + '.tmp', filename);
}

async function rpcMain(solution) {
  const readline = require('node:readline');
  const graph = {objects: new Map(), identities: new Map()};
  graph.identities.next = 0;
  let callable;
  const lines = readline.createInterface({input: process.stdin, crlfDelay: Infinity});
  for await (const line of lines) {
    const test = JSON.parse(line);
    if (test.close) break;
    if (callable === undefined) {
      const load = await captureStreams(async () => resolveCallable(await loadSolution(solution), CONFIG.entrypoint));
      if (load.raised) throw load.error;
      callable = load.value;
    }
    const observation = await observe(test, callable, graph);
    fs.writeSync(Number(process.env.BABEL_RPC_FD), JSON.stringify(observation) + '\n');
  }
}

async function main() {
  const [solution, result] = process.argv.slice(2);
  const progress = {observations: [], complete: false};
  persist(result, progress);
  try {
    if (process.argv[4] === '--rpc') { await rpcMain(solution); return; }
    const request = fs.readFileSync(0, 'utf8');
    const tests = request ? JSON.parse(request).cases : DEFAULT_CASES;
    let callable;
    for (const test of tests) {
      if (test.op !== 'loop' && callable === undefined) {
        const load = await captureStreams(async () => resolveCallable(await loadSolution(solution), CONFIG.entrypoint));
        if (load.raised) throw load.error;
        callable = load.value;
      }
      progress.observations.push(await observe(test, callable));
      persist(result, progress);
    }
    progress.complete = true;
    persist(result, progress);
  } catch (_) {
    process.exitCode = 2;
  }
}

main().catch(() => { process.exitCode = 2; });
