/* Run: node --test tests/test_raw_graph.js. No browser or third-party test packages needed. */
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const script = fs.readFileSync(path.join(__dirname, '../site/js/rawgraph.js'), 'utf8');
const base = 'https://example.test/';
const fixture = () => ({
  format: 'ueno-rdf-quads-v1',
  nodes: [
    { id: base + 'owner', kind: 'resource', label: 'Owner' },
    { id: base + 'bank', kind: 'resource', label: 'Bank', types: [base + 'Organization'] },
    { id: base + 'claim', kind: 'resource' },
    { id: base + 'article', kind: 'resource' },
    { id: '_:evidence', kind: 'blank' },
    { id: 'literal:amount', kind: 'literal', value: '001', datatype: 'http://www.w3.org/2001/XMLSchema#integer' },
    { id: 'literal:english', kind: 'literal', value: 'Bank', language: 'en' },
    { id: 'literal:spanish', kind: 'literal', value: 'Banco', language: 'es' },
    { id: base + 'island', kind: 'resource' },
    { id: base + 'Organization', kind: 'resource' },
  ],
  predicates: ['owns', 'controls', 'subject', 'object', 'source', 'type', 'amount', 'label', 'supports', 'self', 'seeAlso', 'sameAs'].map(p => base + p),
  graphs: [base + 'press', base + 'regulator', base + 'ontology'],
  quads: [
    [0, 0, 1, 0], // Same SPO, two source voices: both must survive.
    [0, 0, 1, 1],
    [0, 1, 1, 0], // Same endpoints, different predicate: also separate.
    [2, 2, 0, 0],
    [2, 3, 1, 0],
    [2, 4, 3, 0],
    [1, 5, 9, 2],
    [1, 6, 5, 0],
    [1, 7, 6, 0],
    [1, 7, 7, 1],
    [4, 8, 2, 1],
    [0, 9, 0, 1],
    [8, 7, 6, 0], // A shared literal must not become a traversal bridge.
    [9, 10, 3, 2], // Joins two depth-two boundary vertices.
    [1, 11, 1, 0],
  ],
});
const state = overrides => Object.assign({
  focus: base + 'owner', whole: false, depth: 1, limit: 1000,
  graph: '', predicate: '', literals: true,
}, overrides);
const plain = value => JSON.parse(JSON.stringify(value));
const indices = selection => Array.from(selection.allEdges, edge => edge.index).sort((a, b) => a - b);

function loadModel() {
  const context = vm.createContext({ window: { UC: {} } });
  vm.runInContext(script, context, { filename: 'rawgraph.js' });
  return context.window.UC.rawGraph;
}

test('whole selection preserves every directed quad, parallel predicate and named-graph voice', () => {
  const api = loadModel(), data = fixture(), before = JSON.stringify(data);
  const m = api.model(data), selection = api.select(m, state({ whole: true }));
  assert.equal(selection.totalEdges, 15);
  assert.deepEqual(indices(selection), Array.from({ length: 15 }, (_, i) => i));
  assert.deepEqual(plain(selection.allEdges.filter(e => e.source === 0 && e.target === 1)), [
    { index: 0, source: 0, target: 1, predicate: 0, graph: 0 },
    { index: 1, source: 0, target: 1, predicate: 0, graph: 1 },
    { index: 2, source: 0, target: 1, predicate: 1, graph: 0 },
  ]);
  assert.equal(m.adjacent[0].filter(index => index === 11).length, 1, 'self-loop occurs once in adjacency');
  assert.equal(JSON.stringify(data), before, 'selection must not mutate the stored dataset');
});

test('depth follows stored edges in both directions without projecting claim links', () => {
  const api = loadModel(), m = api.model(fixture());
  assert.deepEqual(indices(api.select(m, state())), [0, 1, 2, 3, 11]);
  const two = api.select(m, state({ depth: 2 }));
  assert.deepEqual(indices(two), [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 14]);
  // Contract: traversed BFS edges, not an induced subgraph of all boundary nodes.
  assert.ok(!indices(two).includes(13));
  const three = api.select(m, state({ depth: 3 }));
  assert.ok(indices(three).includes(13));
  assert.ok(!indices(three).includes(12), 'shared literal must not connect the otherwise separate island');
  assert.ok(!three.ids.includes(8));
  assert.ok(!three.allEdges.some(e => e.source === 0 && e.target === 3), 'no invented owner-to-source edge');
  assert.deepEqual(indices(api.select(m, state({ focus: base + 'claim' }))), [3, 4, 5, 10]);
});

test('graph and predicate filters apply before traversal, including index zero', () => {
  const api = loadModel(), m = api.model(fixture());
  assert.deepEqual(indices(api.select(m, state({ predicate: '0', graph: '1', depth: 3 }))), [1]);
  assert.deepEqual(indices(api.select(m, state({ predicate: '1', graph: '0' }))), [2]);
  const excluded = api.select(m, state({ graph: '2', depth: 3 }));
  assert.deepEqual(indices(excluded), []);
  assert.deepEqual(Array.from(excluded.ids), [0], 'focused resource remains visible with no matching edges');
  assert.deepEqual(indices(api.select(m, state({ whole: true, graph: '2' }))), [6, 13]);
});

test('literal filter omits literal quads; focused literals expose their real incoming edges', () => {
  const api = loadModel(), m = api.model(fixture());
  const noLiterals = api.select(m, state({ whole: true, literals: false }));
  assert.deepEqual(indices(noLiterals), [0, 1, 2, 3, 4, 5, 6, 10, 11, 13, 14]);
  assert.ok(noLiterals.ids.every(i => m.data.nodes[i].kind !== 'literal'));
  const focused = api.select(m, state({ focus: 'literal:english', depth: 1 }));
  assert.deepEqual(indices(focused), [8, 12]);
  assert.deepEqual(Array.from(focused.ids).sort((a, b) => a - b), [1, 6, 8]);
});

test('render budget caps visible vertices but retains complete selection and focus', () => {
  const api = loadModel(), m = api.model(fixture());
  const complete = api.select(m, state({ depth: 3 }));
  const limited = api.select(m, state({ depth: 3, limit: 2 }));
  assert.equal(limited.ids.length, 2);
  assert.equal(limited.totalNodes, complete.totalNodes);
  assert.equal(limited.totalEdges, complete.totalEdges);
  assert.deepEqual(plain(limited.allEdges), plain(complete.allEdges));
  assert.ok(limited.edges.length < limited.totalEdges);
  assert.ok(limited.edges.every(e => limited.ids.includes(e.source) && limited.ids.includes(e.target)));
  const bankOnly = api.select(m, state({ focus: base + 'bank', limit: 1 }));
  assert.deepEqual(Array.from(bankOnly.ids), [1], 'focus survives when incoming source sorts first');
  assert.deepEqual(plain(bankOnly.edges).map(e => e.index), [14]);
});

/* Minimal DOM and force-layout stubs exercise the real download callback, not a copy
 * of the serializer. No rendering or browser automation is performed. */
function renderHarness(data) {
  const elements = [], downloads = [], blobs = [];
  class Element {
    constructor(tag, attrs, children) {
      this.tag = tag; this.attrs = attrs || {}; this.children = children;
      Object.assign(this, this.attrs); elements.push(this);
    }
    append(...children) { this.children.push(...children); }
    replaceChildren(...children) { this.children = children; }
    addEventListener() {}
    getBoundingClientRect() { return { left: 0, top: 0, width: 900, height: 700 }; }
    click() { downloads.push(this.attrs); }
  }
  const h = (tag, attrs, ...children) => new Element(tag, attrs, children);
  const chain = () => {
    const obj = {};
    for (const key of ['strength', 'distance', 'distanceMax']) obj[key] = () => obj;
    return obj;
  };
  const transform = (x = 0, y = 0, k = 1) => ({
    x, y, k,
    translate(dx, dy) { return transform(x + dx, y + dy, k); },
    scale(factor) { return transform(x, y, k * factor); },
    invert(p) { return [(p[0] - x) / k, (p[1] - y) / k]; },
  });
  const d3 = {
    zoomIdentity: transform(),
    zoom() {
      const zoom = () => {};
      for (const method of ['scaleExtent', 'filter', 'on']) zoom[method] = () => zoom;
      zoom.transform = () => {}; zoom.scaleBy = () => {};
      return zoom;
    },
    select() { const s = { call(fn, ...args) { fn(s, ...args); return s; }, on() { return s; } }; return s; },
    forceSimulation() {
      const forces = {}, simulation = {
        force(name, value) { if (arguments.length === 1) return forces[name]; forces[name] = value; return simulation; },
      };
      for (const method of ['velocityDecay', 'alphaDecay', 'on', 'stop', 'alpha', 'restart', 'tick']) simulation[method] = () => simulation;
      return simulation;
    },
    forceLink: chain, forceCollide: chain, forceManyBody: chain, forceX: chain, forceY: chain,
    extent(values, accessor) { const numbers = values.map(accessor); return [Math.min(...numbers), Math.max(...numbers)]; },
  };
  const UC = { h, L: english => english, resolve: () => null, token: () => '#000' };
  const context = vm.createContext({
    window: { UC, matchMedia: () => ({ matches: true }), devicePixelRatio: 1 }, d3,
    fetch: async () => ({ ok: true, json: async () => data }),
    ResizeObserver: class { observe() {} disconnect() {} },
    requestAnimationFrame: () => 1, cancelAnimationFrame() {},
    Blob,
    URL: { createObjectURL(blob) { blobs.push(blob); return 'blob:test'; }, revokeObjectURL() {} },
    setTimeout(callback) { callback(); },
  });
  vm.runInContext(script, context, { filename: 'rawgraph.js' });
  return {
    UC, elements, downloads, blobs,
    async exportSelection(selectionState) {
      UC.views.rawgraph.render(h('main'), null, selectionState);
      await new Promise(resolve => setImmediate(resolve));
      const status = elements.find(e => e.attrs.role === 'status');
      assert.match(status.textContent, /RDF edges in this selection/, 'view must finish loading before export');
      const button = elements.find(e => e.tag === 'button' && e.children[0] === 'Export selected RDF');
      assert.ok(button, 'real export button is present');
      button.onclick();
      assert.equal(downloads.length, 1);
      assert.equal(downloads[0].download, 'ueno-rdf-selection.json');
      assert.equal(blobs[0].type, 'application/json');
      UC.onLeave();
      return JSON.parse(await blobs[0].text());
    },
  };
}

const semanticQuads = data => data.quads.map(([s, p, o, g]) => JSON.stringify([
  data.nodes[s], data.predicates[p], data.nodes[o], data.graphs[g],
])).sort();

test('export uses complete selection beyond render budget and remaps indices into reusable v1 data', async () => {
  const data = fixture(), harness = renderHarness(data);
  const chosen = state({ focus: base + 'claim', limit: 1 });
  const payload = await harness.exportSelection(chosen);
  assert.equal(payload.format, data.format);
  assert.equal(payload.nodes.length, 5);
  assert.equal(payload.quads.length, 4);
  assert.ok(payload.quads.every(([s, , o]) => s >= 0 && o >= 0 && s < payload.nodes.length && o < payload.nodes.length));
  assert.deepEqual(semanticQuads(payload), semanticQuads({ ...data, quads: [3, 4, 5, 10].map(i => data.quads[i]) }));
  const imported = harness.UC.rawGraph.model(payload);
  assert.equal(harness.UC.rawGraph.select(imported, state({ whole: true })).totalEdges, 4);
});

test('whole export preserves named-graph voices, blank nodes and full literal metadata', async () => {
  const data = fixture(), payload = await renderHarness(data).exportSelection(state({ whole: true, limit: 2 }));
  assert.equal(payload.quads.length, 15);
  assert.deepEqual(semanticQuads(payload), semanticQuads(data));
  assert.deepEqual(payload.graphs, data.graphs);
  assert.deepEqual(payload.predicates, data.predicates);
  assert.deepEqual(payload.nodes.find(n => n.id === 'literal:amount'), data.nodes[5]);
  assert.deepEqual(payload.nodes.find(n => n.id === 'literal:english'), data.nodes[6]);
  assert.deepEqual(payload.nodes.find(n => n.id === '_:evidence'), data.nodes[4]);
});
