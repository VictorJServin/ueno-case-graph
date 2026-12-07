/* Actual RDF subjects/objects and predicate edges. No projected or inferred party links. */
(function () {
  'use strict';
  var UC = window.UC, h = UC.h, L = UC.L, cache;
  function short(id) { return String(id).replace(/^.*[/#]/, ''); }
  function label(n) { return n.label || (n.kind === 'literal' ? n.value : n.id.includes('/ueno-case/id/') ? n.id.split('/ueno-case/id/')[1] : short(n.id)); }
  function load() {
    if (!cache) cache = fetch('data/raw_graph.json').then(function (r) { if (!r.ok) throw new Error('RDF graph: HTTP ' + r.status); return r.json(); }).catch(function (e) { cache = null; throw e; });
    return cache;
  }
  function model(data) {
    var adjacent = data.nodes.map(function () { return []; }), byId = {};
    data.nodes.forEach(function (n, i) { byId[n.id] = i; });
    data.quads.forEach(function (q, i) { adjacent[q[0]].push(i); if (q[2] !== q[0]) adjacent[q[2]].push(i); });
    return { data: data, adjacent: adjacent, byId: byId };
  }
  function select(m, state) {
    var data = m.data, accepted = new Set(), distance = new Map(), queue = [];
    function allows(q) { return (state.graph === '' || q[3] === Number(state.graph)) && (state.predicate === '' || q[1] === Number(state.predicate)) && (state.literals || data.nodes[q[2]].kind !== 'literal'); }
    var start = m.byId[state.focus];
    if (state.whole || start == null) data.quads.forEach(function (q, i) { if (allows(q)) accepted.add(i); });
    else {
      distance.set(start, 0); queue.push(start);
      for (var head = 0; head < queue.length; head++) {
        var at = queue[head], depth = distance.get(at);
        if (depth >= state.depth || (depth > 0 && data.nodes[at].kind === 'literal')) continue;
        m.adjacent[at].forEach(function (i) {
          var q = data.quads[i]; if (!allows(q)) return;
          accepted.add(i); var next = q[0] === at ? q[2] : q[0];
          if (!distance.has(next)) { distance.set(next, depth + 1); queue.push(next); }
        });
      }
    }
    var ids = new Set(), edges = [];
    accepted.forEach(function (i) { var q = data.quads[i]; ids.add(q[0]); ids.add(q[2]); edges.push({ index: i, source: q[0], target: q[2], predicate: q[1], graph: q[3] }); });
    if (!state.whole && start != null) ids.add(start);
    // The exact selected result is retained for export; the render budget is explicit in the UI.
    var all = Array.from(ids), shown = new Set(all.slice(0, state.limit));
    if (start != null && !state.whole && !shown.has(start)) { shown.delete(all[state.limit - 1]); shown.add(start); }
    return { ids: Array.from(shown), edges: edges.filter(function (e) { return shown.has(e.source) && shown.has(e.target); }), totalNodes: ids.size, totalEdges: edges.length, allEdges: edges };
  }
  UC.rawGraph = { model: model, select: select };
  UC.views = UC.views || {};
  UC.views.rawgraph = { render: function (root, sub, state) {
    var alive = true, simulation, observer, frame, data, m, nodes = [], edges = [], byIndex = {}, selection, transform = d3.zoomIdentity, W = 900, H = 700, dragging, moved;
    if (!state.focus) state.focus = 'https://w3id.org/ueno-case/id/org/ueno-bank';
    if (state.depth == null) state.depth = 1;
    if (state.limit == null) state.limit = 500;
    if (state.graph == null) state.graph = '';
    if (state.predicate == null) state.predicate = '';
    if (state.running == null) state.running = !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (state.gravity == null) state.gravity = 0.045;
    if (state.repulsion == null) state.repulsion = 180;
    if (state.distance == null) state.distance = 85;
    if (state.labels == null) state.labels = true;
    var positions = state.positions || (state.positions = {});
    root.append(h('div', { class: 'view-head' }, h('h2', null, L('Pure graph · vertices and RDF edges', 'Grafo puro · vértices y aristas RDF')),
      h('p', null, L('Explore the stored subjects, predicates and objects. Assertions, sources and ontology terms remain separate vertices. Each directed edge is an actual RDF statement; its named graph preserves the source voice.', 'Explore sujetos, predicados y objetos almacenados. Las afirmaciones, fuentes y términos de ontología conservan sus propios vértices. Cada arista dirigida es una declaración RDF; su grafo conserva la voz de origen.'))));
    var side = h('div', { class: 'raw-side stack' }), stage = h('div', { class: 'raw-stage' }), panel = h('div', { class: 'card raw-panel stack', 'aria-live': 'polite' });
    var canvas = h('canvas', { tabindex: '0', 'aria-label': L('RDF graph. Use search and vertex list for keyboard exploration.', 'Grafo RDF. Use el buscador y la lista de vértices para explorar con teclado.') }), status = h('p', { class: 'small', role: 'status' }, L('Loading RDF graph…', 'Cargando grafo RDF…'));
    stage.append(canvas); var layout = h('div', { class: 'raw-layout' }, side, h('div', { class: 'stack' }, status, stage), panel); root.append(layout);
    var zoom = d3.zoom().scaleExtent([0.03, 12]).filter(function (e) { return e.type === 'wheel' || (!e.button && !hit(e)); }).on('zoom', function (e) { transform = e.transform; drawSoon(); });
    d3.select(canvas).call(zoom).on('dblclick.zoom', null);
    function button(text, fn) { return h('button', { type: 'button', class: 'btn sm', onclick: fn }, text); }
    function field(title, el) { return h('label', { class: 'raw-field' }, h('span', null, title), el); }
    function selectBox(options, value, fn) { var el = h('select'); options.forEach(function (o) { el.append(h('option', { value: o[0] }, o[1])); }); el.value = String(value); el.onchange = function () { fn(el.value); }; return el; }
    function toggle(title, value, fn) { var el = h('input', { type: 'checkbox' }); el.checked = value; el.onchange = function () { fn(el.checked); }; return h('label', { class: 'row' }, el, title); }
    function controls() {
      side.replaceChildren();
      var find = h('input', { type: 'search', placeholder: L('Name, vertex ID or literal', 'Nombre, ID de vértice o literal'), 'aria-label': L('Find a graph vertex', 'Buscar un vértice') }), results = h('div', { class: 'raw-results' });
      find.oninput = function () {
        results.replaceChildren(); var q = find.value.trim().toLocaleLowerCase(); if (!q) return;
        data.nodes.map(function (n, i) { return [n, i]; }).filter(function (v) { return (label(v[0]) + ' ' + v[0].id).toLocaleLowerCase().includes(q); }).slice(0, 18).forEach(function (v) { results.append(button(label(v[0]).slice(0, 95), function () { focus(v[1]); })); });
      };
      side.append(h('div', { class: 'card stack' }, h('h3', null, L('Explore vertices', 'Explorar vértices')), find, results,
        button(L('Ueno Bank neighbourhood', 'Entorno de Ueno Bank'), function () { focus(m.byId['https://w3id.org/ueno-case/id/org/ueno-bank']); }),
        button(L('Whole graph', 'Grafo completo'), function () { state.whole = true; rebuild(); }),
        field(L('Traversal depth', 'Profundidad'), selectBox([[1, '1'], [2, '2'], [3, '3']], state.depth, function (v) { state.depth = Number(v); rebuild(); })),
        field(L('Vertex limit', 'Límite de vértices'), selectBox([[250, '250'], [500, '500'], [1000, '1,000'], [3000, '3,000'], [1000000, L('All (may be slower)', 'Todos (puede ser lento)')]], state.limit, function (v) { state.limit = Number(v); rebuild(); }))));
      side.append(h('div', { class: 'card stack' }, h('h3', null, L('RDF filters', 'Filtros RDF')),
        field(L('Named graph', 'Grafo de origen'), selectBox([['', L('All named graphs', 'Todos los grafos')]].concat(data.graphs.map(function (g, i) { return [i, short(g)]; })), state.graph, function (v) { state.graph = v; rebuild(); })),
        field(L('Predicate', 'Predicado'), selectBox([['', L('All predicates', 'Todos los predicados')]].concat(data.predicates.map(function (p, i) { return [i, short(p)]; })), state.predicate, function (v) { state.predicate = v; rebuild(); })),
        toggle(L('Include literal values', 'Incluir valores literales'), !!state.literals, function (v) { state.literals = v; rebuild(); }),
        toggle(L('Vertex labels', 'Etiquetas de vértices'), state.labels, function (v) { state.labels = v; drawSoon(); }),
        toggle(L('Predicate labels', 'Etiquetas de predicados'), !!state.edgeLabels, function (v) { state.edgeLabels = v; drawSoon(); })));
      var physics = h('div', { class: 'card stack' }, h('h3', null, L('Movement', 'Movimiento')));
      physics.append(button(state.running ? L('Pause layout', 'Pausar movimiento') : L('Resume layout', 'Reanudar movimiento'), function () { state.running = !state.running; applyForces(); controls(); }));
      [[L('Gravity', 'Gravedad'), 'gravity', 0, 0.2, 0.005], [L('Repulsion', 'Repulsión'), 'repulsion', 0, 900, 10], [L('Link distance', 'Distancia de aristas'), 'distance', 20, 240, 5]].forEach(function (spec) {
        var out = h('output', null, state[spec[1]]), input = h('input', { type: 'range', min: spec[2], max: spec[3], step: spec[4], value: state[spec[1]], 'aria-label': spec[0] });
        input.oninput = function () { state[spec[1]] = Number(input.value); out.textContent = input.value; applyForces(); };
        physics.append(field(spec[0], h('div', { class: 'row' }, input, out)));
      });
      physics.append(button(L('Release pinned vertices', 'Liberar vértices fijos'), function () { nodes.forEach(function (n) { n.fx = n.fy = null; }); applyForces(); }), button(L('Reset layout', 'Reiniciar distribución'), function () { if (simulation) simulation.stop(); nodes = []; state.positions = positions = {}; rebuild(); }));
      side.append(physics, h('p', { class: 'small muted' }, L('Drag a vertex to pin it. Double-click it to release it. Drag the background to pan; scroll to zoom.', 'Arrastre un vértice para fijarlo. Haga doble clic para liberarlo. Arrastre el fondo para desplazar; use la rueda para acercar.')));
    }
    var toolbar = h('div', { class: 'raw-tools' }, button('−', function () { d3.select(canvas).call(zoom.scaleBy, 0.8); }), button('+', function () { d3.select(canvas).call(zoom.scaleBy, 1.25); }), button(L('Fit', 'Ajustar'), fit), button(L('Fullscreen', 'Pantalla completa'), function () { if (document.fullscreenElement) document.exitFullscreen(); else stage.requestFullscreen().catch(function () {}); }), button(L('Export selected RDF', 'Exportar RDF seleccionado'), function () {
      var ids = new Set(); selection.allEdges.forEach(function (e) { ids.add(e.source); ids.add(e.target); });
      var selectedIds = Array.from(ids), remap = new Map(selectedIds.map(function (id, index) { return [id, index]; }));
      var payload = { format: data.format, nodes: selectedIds.map(function (i) { return data.nodes[i]; }), predicates: data.predicates, graphs: data.graphs, quads: selection.allEdges.map(function (e) { var q = data.quads[e.index]; return [remap.get(q[0]), q[1], remap.get(q[2]), q[3]]; }) };
      var url = URL.createObjectURL(new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' })), a = h('a', { href: url, download: 'ueno-rdf-selection.json' }); a.click(); setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
    })); stage.append(toolbar);
    function focus(i) { if (i == null) return; state.focus = data.nodes[i].id; state.whole = false; state.selected = i; rebuild(); }
    function size() { var r = stage.getBoundingClientRect(), ratio = Math.min(2, window.devicePixelRatio || 1); W = Math.max(200, r.width); H = Math.max(300, r.height); canvas.width = W * ratio; canvas.height = H * ratio; drawSoon(); }
    function applyForces() {
      if (!simulation) return;
      simulation.force('charge', d3.forceManyBody().strength(-state.repulsion).distanceMax(900)).force('x', d3.forceX(0).strength(state.gravity)).force('y', d3.forceY(0).strength(state.gravity));
      simulation.force('link').distance(state.distance); simulation.alpha(0.5);
      if (state.running) simulation.restart(); else { simulation.stop(); drawSoon(); }
    }
    function rebuild() {
      if (simulation) simulation.stop();
      nodes.forEach(function (n) { positions[n.id] = { x: n.x, y: n.y, fx: n.fx, fy: n.fy }; });
      selection = select(m, state); byIndex = {};
      nodes = selection.ids.map(function (i, order) { var old = positions[data.nodes[i].id], angle = order * 2.39996, r = 16 * Math.sqrt(order + 1), n = { index: i, id: data.nodes[i].id, term: data.nodes[i], x: old ? old.x : Math.cos(angle) * r, y: old ? old.y : Math.sin(angle) * r, fx: old && old.fx, fy: old && old.fy }; byIndex[i] = n; return n; });
      edges = selection.edges.map(function (e) { return Object.assign({}, e, { source: byIndex[e.source], target: byIndex[e.target] }); });
      simulation = d3.forceSimulation(nodes).force('link', d3.forceLink(edges).distance(state.distance).strength(0.18)).force('collide', d3.forceCollide(10)).velocityDecay(0.4).alphaDecay(0.035).on('tick', drawSoon).stop();
      applyForces(); simulation.stop(); for (var t = 0; t < (nodes.length > 3000 ? 15 : 45); t++) simulation.tick(); if (state.running) simulation.restart();
      status.textContent = nodes.length + ' / ' + selection.totalNodes + L(' vertices · ', ' vértices · ') + edges.length + ' / ' + selection.totalEdges + L(' RDF edges in this selection', ' aristas RDF en esta selección') + (nodes.length < selection.totalNodes ? L(' · Display limited; increase Vertex limit. Export contains the complete selection.', ' · Vista limitada; aumente el límite. La exportación contiene la selección completa.') : '');
      controls(); inspectNode(state.selected != null && byIndex[state.selected] ? state.selected : byIndex[m.byId[state.focus]] ? m.byId[state.focus] : selection.ids[0]); fit();
    }
    function fit() { if (!nodes.length) return; var xs = d3.extent(nodes, function (n) { return n.x; }), ys = d3.extent(nodes, function (n) { return n.y; }), k = Math.min(2.5, 0.84 * Math.min(W / Math.max(100, xs[1] - xs[0]), H / Math.max(100, ys[1] - ys[0]))); d3.select(canvas).call(zoom.transform, d3.zoomIdentity.translate(W / 2 - (xs[0] + xs[1]) * k / 2, H / 2 - (ys[0] + ys[1]) * k / 2).scale(k)); }
    function drawSoon() { if (alive && !frame) frame = requestAnimationFrame(function () { frame = null; draw(); }); }
    function draw() {
      if (!alive) return; var ctx = canvas.getContext('2d'), ratio = canvas.width / W, ink = UC.token('--ink'), muted = UC.token('--muted'); ctx.setTransform(ratio, 0, 0, ratio, 0, 0); ctx.clearRect(0, 0, W, H); ctx.save(); ctx.translate(transform.x, transform.y); ctx.scale(transform.k, transform.k);
      edges.forEach(function (e) { var dx = e.target.x - e.source.x, dy = e.target.y - e.source.y, len = Math.hypot(dx, dy) || 1, ux = dx / len, uy = dy / len, x = e.target.x - ux * 8, y = e.target.y - uy * 8; ctx.strokeStyle = e.index === state.edge ? UC.token('--focus') : muted; ctx.globalAlpha = e.index === state.edge ? 1 : 0.25; ctx.lineWidth = (e.index === state.edge ? 2.5 : 0.8) / transform.k; ctx.beginPath(); ctx.moveTo(e.source.x, e.source.y); ctx.lineTo(x, y); ctx.stroke(); if (transform.k > 0.45 || e.index === state.edge) { var ar = 4 / transform.k; ctx.fillStyle = ctx.strokeStyle; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x - ux * ar - uy * ar / 2, y - uy * ar + ux * ar / 2); ctx.lineTo(x - ux * ar + uy * ar / 2, y - uy * ar - ux * ar / 2); ctx.fill(); }
        if ((state.edgeLabels && edges.length < 900 && transform.k > 0.7) || e.index === state.edge) { ctx.globalAlpha = 1; ctx.font = (10 / transform.k) + 'px sans-serif'; ctx.fillStyle = ink; ctx.fillText(short(data.predicates[e.predicate]), (e.source.x + e.target.x) / 2, (e.source.y + e.target.y) / 2); }
      });
      nodes.forEach(function (n) { var term = n.term, party = /\/id\/(person|org|auth)\//.test(n.id), selected = n.index === state.selected, r = party && UC.media && UC.media.get(n.id) ? 13 : term.kind === 'literal' ? 4 : 7; ctx.globalAlpha = 1; ctx.fillStyle = term.kind === 'literal' ? '#c7944c' : /\/src\//.test(n.id) ? '#8674aa' : party ? '#367e81' : '#718ba8'; ctx.beginPath(); ctx.arc(n.x, n.y, r, 0, Math.PI * 2); ctx.fill(); if (party && UC.media) UC.media.draw(ctx, n.id, n.x, n.y, r, drawSoon); ctx.strokeStyle = selected ? UC.token('--focus') : n.fx != null ? '#c35b37' : UC.token('--card'); ctx.lineWidth = (selected ? 3 : 1) / transform.k; ctx.stroke();
        if (state.labels && (selected || transform.k > 1.3 || nodes.length < 90)) { ctx.fillStyle = ink; ctx.font = (11 / transform.k) + 'px sans-serif'; ctx.textAlign = 'center'; ctx.fillText(label(term).slice(0, 42), n.x, n.y + r + 13 / transform.k); }
      }); ctx.restore(); ctx.globalAlpha = 1;
    }
    function point(e) { var r = canvas.getBoundingClientRect(); return transform.invert([e.clientX - r.left, e.clientY - r.top]); }
    function hit(e) { if (!data || e.clientX == null) return null; var p = point(e), best, d = 18 / transform.k; nodes.forEach(function (n) { var delta = Math.hypot(n.x - p[0], n.y - p[1]); if (delta < d) { d = delta; best = n; } }); return best; }
    function inspectNode(i) {
      panel.replaceChildren(); if (i == null) { panel.append(h('p', null, L('No vertices match these filters.', 'No hay vértices para estos filtros.'))); return; }
      state.selected = i; state.edge = null; var n = data.nodes[i]; panel.append(h('h3', null, label(n).slice(0, 160)), h('code', { class: 'raw-uri' }, n.id));
      if (UC.media && UC.media.get(n.id)) panel.append(UC.media.card(n.id));
      if (n.datatype) panel.append(h('p', null, L('Datatype: ', 'Tipo de dato: ') + n.datatype)); if (n.language) panel.append(h('p', null, L('Language: ', 'Idioma: ') + n.language));
      var existing = UC.resolve(n.id.replace('https://w3id.org/ueno-case/id/', 'ucr:')); if (existing) panel.append(button(L('Open source details', 'Abrir detalle y fuentes'), function () { UC.prov.open(existing['@id']); }));
      panel.append(button(L('Focus this vertex', 'Enfocar este vértice'), function () { focus(i); }));
      var neighbours = m.adjacent[i]; panel.append(h('h4', null, neighbours.length + L(' stored RDF edges', ' aristas RDF almacenadas')));
      var list = h('div', { class: 'raw-edge-list' }); neighbours.slice(0, 150).forEach(function (ei) { var q = data.quads[ei], target = q[0] === i ? q[2] : q[0]; list.append(button((q[0] === i ? '→ ' : '← ') + short(data.predicates[q[1]]) + ' · ' + label(data.nodes[target]).slice(0, 80), function () { inspectEdge(ei); })); }); panel.append(list);
      if (neighbours.length > 150) panel.append(h('p', { class: 'small' }, L('First 150 shown. Filter by predicate or export the complete selection.', 'Se muestran las primeras 150. Filtre por predicado o exporte la selección completa.'))); drawSoon();
    }
    function inspectEdge(i) { state.edge = i; var q = data.quads[i]; panel.replaceChildren(h('h3', null, L('Stored RDF statement', 'Declaración RDF almacenada'))); [[L('Subject', 'Sujeto'), q[0]], [L('Object', 'Objeto'), q[2]]].forEach(function (v) { panel.append(h('h4', null, v[0]), button(label(data.nodes[v[1]]).slice(0, 150), function () { inspectNode(v[1]); }), h('code', { class: 'raw-uri' }, data.nodes[v[1]].id)); }); panel.append(h('h4', null, L('Predicate', 'Predicado')), h('code', { class: 'raw-uri' }, data.predicates[q[1]]), h('h4', null, L('Named graph', 'Grafo de origen')), h('code', { class: 'raw-uri' }, data.graphs[q[3]])); drawSoon(); }
    canvas.addEventListener('pointerdown', function (e) { var n = hit(e); if (!n || e.button) return; dragging = n; moved = false; n.fx = n.x; n.fy = n.y; canvas.setPointerCapture(e.pointerId); });
    canvas.addEventListener('pointermove', function (e) { if (!dragging) return; var p = point(e); if (Math.hypot(dragging.x - p[0], dragging.y - p[1]) > 2 / transform.k) moved = true; dragging.x = dragging.fx = p[0]; dragging.y = dragging.fy = p[1]; if (simulation && state.running) simulation.alpha(0.25).restart(); drawSoon(); });
    canvas.addEventListener('pointerup', function () { if (dragging && !moved) inspectNode(dragging.index); dragging = null; });
    canvas.addEventListener('pointercancel', function () { dragging = null; });
    canvas.addEventListener('dblclick', function (e) { var n = hit(e); if (n) { n.fx = n.fy = null; applyForces(); } });
    canvas.addEventListener('click', function (e) { if (moved || hit(e)) return; var p = point(e), best, distance = 6 / transform.k; edges.forEach(function (edge) { var a = edge.source, b = edge.target, dx = b.x - a.x, dy = b.y - a.y, t = Math.max(0, Math.min(1, ((p[0] - a.x) * dx + (p[1] - a.y) * dy) / (dx * dx + dy * dy || 1))), d = Math.hypot(p[0] - a.x - t * dx, p[1] - a.y - t * dy); if (d < distance) { best = edge; distance = d; } }); if (best) inspectEdge(best.index); });
    UC.onLeave = function () { alive = false; if (simulation) simulation.stop(); if (observer) observer.disconnect(); if (frame) cancelAnimationFrame(frame); d3.select(canvas).on('.zoom', null); nodes.forEach(function (n) { positions[n.id] = { x: n.x, y: n.y, fx: n.fx, fy: n.fy }; }); };
    load().then(function (value) { if (!alive) return; data = value; m = model(data); observer = new ResizeObserver(size); observer.observe(stage); size(); rebuild(); }).catch(function (e) { if (alive) status.textContent = String(e.message || e); });
  } };
})();
