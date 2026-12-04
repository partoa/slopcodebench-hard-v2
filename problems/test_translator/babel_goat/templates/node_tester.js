#!/usr/bin/env node
// BABEL_GOAT_CONFIG __CONFIG_JSON__
/* Generated JavaScript / TypeScript runtime. No export convention is required. */
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const nodeModule = require('node:module');
const { pathToFileURL, fileURLToPath } = require('node:url');
const CONFIG = __CONFIG_JSON__;
const DEFAULT_CASES = __CASES_JSON__;

function decode(value) {
  switch (value.t) {
    case 'none': return null;
    case 'bool': case 'str': return value.v;
    case 'int': {
      const integer = BigInt(value.v);
      return integer <= BigInt(Number.MAX_SAFE_INTEGER) && integer >= BigInt(Number.MIN_SAFE_INTEGER)
        ? Number(integer) : integer;
    }
    case 'float': return value.v === 'inf' ? Infinity : value.v === '-inf' ? -Infinity : Number(value.v);
    case 'list': case 'tuple': return value.v.map(decode);
    case 'dict': {
      const object = {};
      for (const [key, item] of value.v) {
        Object.defineProperty(object, key, {value: decode(item), enumerable: true, writable: true, configurable: true});
      }
      return object;
    }
    default: throw new Error('unsupported encoded value');
  }
}

function deepEqual(actual, expected) {
  if (Array.isArray(expected)) {
    return Array.isArray(actual) && actual.length === expected.length &&
      expected.every((item, index) => deepEqual(actual[index], item));
  }
  if (expected !== null && typeof expected === 'object') {
    if (actual === null || typeof actual !== 'object' || Array.isArray(actual)) return false;
    const keys = Object.keys(expected);
    return Object.keys(actual).length === keys.length && keys.every(key =>
      Object.prototype.hasOwnProperty.call(actual, key) && deepEqual(actual[key], expected[key]));
  }
  const numeric = value => ['number', 'bigint', 'boolean'].includes(typeof value);
  if (numeric(actual) && numeric(expected)) return actual == expected;
  return actual === expected;
}

function truthy(value) {
  if (value === null || value === undefined) return false;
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

async function evaluate(test, callable) {
  const observation = await captureStreams(() => callable(...test.args.map(decode)));
  let passed;
  if (test.op === 'raises') passed = observation.raised;
  else if (observation.raised) passed = false;
  else if (test.op === 'truthy') passed = truthy(observation.value);
  else if (test.op === 'falsey') passed = !truthy(observation.value);
  else {
    const equal = deepEqual(observation.value, decode(test.expected));
    passed = test.op === 'eq' ? equal : !equal;
  }
  return passed && Object.entries(test.streams).every(([name, expected]) => observation[name] === expected);
}

function persist(filename, progress) {
  fs.writeFileSync(filename + '.tmp', JSON.stringify(progress));
  fs.renameSync(filename + '.tmp', filename);
}

async function main() {
  const [solution, result] = process.argv.slice(2);
  const progress = {passed: [], failed: [], complete: false};
  persist(result, progress);
  try {
    const request = fs.readFileSync(0, 'utf8');
    const tests = request ? JSON.parse(request).cases : DEFAULT_CASES;
    const load = await captureStreams(async () => resolveCallable(await loadSolution(solution), CONFIG.entrypoint));
    if (load.raised) throw load.error;
    for (const test of tests) {
      const passed = await evaluate(test, load.value);
      progress[passed ? 'passed' : 'failed'].push(test.id);
      persist(result, progress);
    }
    progress.complete = true;
    persist(result, progress);
  } catch (_) {
    process.exitCode = 2;
  }
}

main().catch(() => { process.exitCode = 2; });
