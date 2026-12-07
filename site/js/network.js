/* network.js - force-directed graph of parties on canvas. Every edge is a bundle of assertions
   (roles, loans, flows, kinship); clicking a node or an edge lists them with provenance. */
(function () {
  "use strict";
  var UC = window.UC, h = UC.h, L = UC.L, prov = UC.prov, ui = UC.ui;

  var KINDS = ["own", "office", "group", "kin", "loan", "flow", "case"];
  var KIND_OF_ROLE = {
    role_shareholder: "own", role_beneficial_owner: "own", role_controlling_group: "own", role_founder: "own",
    role_president: "office", role_vice_president: "office", role_director: "office", role_alternate_director: "office", role_statutory_auditor: "office",
    role_alternate_statutory_auditor: "office", role_officer: "office", role_employee: "office", role_legal_representative: "office", role_registry_agent: "office",
    role_group_role: "group", role_related_group_member: "group", role_relative_of: "kin", role_charged_person: "case"
  };
  function kindLabel(k) {
    return { own: L("Ownership and control", "Propiedad y control"), office: L("Office or job", "Cargo o empleo"), group: L("Group tie", "Vínculo de grupo"), kin: L("Kinship (as stated)", "Parentesco (según se afirma)"),
      loan: L("Loan (lender to borrower)", "Préstamo (acreedor a deudor)"), flow: L("Money flow", "Flujo de dinero"), case: L("Charged in connection with", "Imputado en relación con") }[k];
  }
  var STYLE = { own: { tok: "--own", w: 1.4, dash: [] }, office: { tok: "--muted", w: 0.9, dash: [] }, group: { tok: "--grp", w: 1.3, dash: [2, 3] }, kin: { tok: "--kin", w: 1.6, dash: [6, 4] },
    loan: { tok: "--out", w: 2.2, dash: [], arrow: true }, flow: { tok: "--back", w: 1.5, dash: [], arrow: true }, case: { tok: "--bad", w: 1.1, dash: [8, 3, 2, 3] } };

  var G = null; // edges built once per data load

  function build() {
    if (G) return G;
    var db = UC.db, map = {}, edges = [];
    function add(a, b, kind, n) {
      if (!a || !b || a === b || !db.byId[a] || !db.byId[b]) return;
      var k = a + "|" + b + "|" + kind, e = map[k];
      if (!e) { e = map[k] = { id: k, source: a, target: b, kind: kind, items: [] }; edges.push(e); }
      e.items.push(n);
    }
    db.roles.forEach(function (r) { add(r.holder, r.organisation, KIND_OF_ROLE[r.roleType] || "office", r); });
    db.loans.forEach(function (l) { add(l.lender, l.nominalBorrower, "loan", l); });
    db.flows.forEach(function (f) { add(f.fromParty, f.toParty, "flow", f); });
    var borrowers = db.borrowers, multi = {}, seen = {};
    db.roles.forEach(function (r) {
      if (!borrowers[r.organisation] || r.roleType === "role_relative_of" || r.roleType === "role_charged_person") return;
      var p = db.byId[r.holder];
      if (!p || p["@type"][0] !== "Person") return;
      seen[r.holder] = seen[r.holder] || {};
      seen[r.holder][r.organisation] = 1;
    });
    Object.keys(seen).forEach(function (p) { if (Object.keys(seen[p]).length >= 2) multi[p] = Object.keys(seen[p]); });
    var groupOrgs = { "ucr:org/ueno-bank": 1, "ucr:org/grupo-vazquez": 1 };
    db.roles.forEach(function (r) { if (r.roleType === "role_related_group_member" && db.byId[r.holder] && db.byId[r.holder]["@type"][0] !== "Person") groupOrgs[r.holder] = 1; });
    G = { edges: edges, multi: multi, groupOrgs: groupOrgs };
    return G;
  }

  function defaults(s) {
    UC.filterDefaults(s);
    if (s.preset === undefined) s.preset = "borrowers";
    if (!s.kinds) { s.kinds = {}; var pk = s.preset ? PRESETS[s.preset].kinds : { own: true, office: true, group: true, kin: true, loan: true, flow: true }; KINDS.forEach(function (k) { s.kinds[k] = !!pk[k]; }); }
    if (!s.types) s.types = { Person: true, Organisation: true, Authority: true };
    if (!s.depth) s.depth = 1;
    if (s.preset === undefined) s.preset = "borrowers";
    if (!s.pos) s.pos = {};
    if (!s.pins) s.pins = {};
    if (!s.physics) s.physics = { gravity: 0.055, repulsion: 1, distance: 65, collision: 12, damping: 0.45 };
    if (s.motion === undefined) s.motion = !(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
    if (s.labels === undefined) s.labels = true;
    if (s.images === undefined) s.images = true;
    return s;
  }
  var PRESETS = {
    borrowers: { kinds: { own: true, loan: true }, test: function (e) { var b = UC.db.borrowers; return e.kind === "loan" ? !!b[e.target] : !!b[e.target]; } },
    board: { kinds: { office: true, group: true }, test: function (e) { return !!G.groupOrgs[e.target] || !!G.groupOrgs[e.source]; } },
    money: { kinds: { loan: true, flow: true }, test: function () { return true; } },
    multi: { kinds: { own: true, office: true, group: true }, test: function (e) { return !!G.multi[e.source] && !!UC.db.borrowers[e.target]; } }
  };
  function presetLabel(p) {
    return { borrowers: L("Borrowers and their owners", "Prestatarias y sus dueños"), board: L("Board and group roles", "Directorio y funciones de grupo"), money: L("Money recipients", "Receptores de dinero"), multi: L("People in two or more borrowers", "Personas en dos o más prestatarias") }[p];
  }
  function typeOf(id) { var t = UC.db.byId[id]["@type"][0]; return t === "Party" ? "Organisation" : t; }

  /** Apply filters, preset and focus. Returns {nodes:[{id,deg}], edges:[{..., shown:[assertions]}]} */
  function visible(s) {
    var g = build(), pr = s.preset ? PRESETS[s.preset] : null, out = [], deg = {};
    g.edges.forEach(function (e) {
      if (!s.kinds[e.kind]) return;
      if (pr && !pr.test(e)) return;
      if (!s.types[typeOf(e.source)] || !s.types[typeOf(e.target)]) return;
      var items = e.items.filter(function (n) { return UC.pass(n, s); });
      if (!items.length) return;
      out.push({ id: e.id, source: e.source, target: e.target, kind: e.kind, shown: items, noAmount: e.kind === "flow" && !items.some(function (n) { return n.amount != null; }) });
    });
    if (s.focus && UC.db.byId[s.focus]) {
      var dist = {}; dist[s.focus] = 0;
      for (var d = 0; d < s.depth; d++) {
        out.forEach(function (e) {
          if (dist[e.source] === d && dist[e.target] == null) dist[e.target] = d + 1;
          if (dist[e.target] === d && dist[e.source] == null) dist[e.source] = d + 1;
        });
      }
      out = out.filter(function (e) { return dist[e.source] != null && dist[e.target] != null && (dist[e.source] < s.depth || dist[e.target] < s.depth); });
    }
    out.forEach(function (e) { deg[e.source] = (deg[e.source] || 0) + 1; deg[e.target] = (deg[e.target] || 0) + 1; });
    if (s.focus && UC.db.byId[s.focus] && deg[s.focus] == null) deg[s.focus] = 0;
    var nodes = Object.keys(deg).map(function (id) { return { id: id, deg: deg[id], type: typeOf(id) }; });
    return { nodes: nodes, edges: out };
  }

  /* One stoppable d3 timer owns movement. No extra animation-frame loop. */
  function physics(nodes, edges, settings, w, hgt, onTick, onEnd) {
    var disposed = false, paused = true;
    var pairs = {}, links = [];
    edges.forEach(function (e) { var k = e.source < e.target ? e.source + "|" + e.target : e.target + "|" + e.source; if (!pairs[k]) { pairs[k] = 1; links.push({ source: e.source, target: e.target }); } });
    var sim = d3.forceSimulation(nodes).stop().alphaDecay(0.035)
      .force("link", d3.forceLink(links).id(function (n) { return n.id; }))
      .force("charge", d3.forceManyBody().distanceMax(900))
      .force("collide", d3.forceCollide().iterations(2))
      .force("x", d3.forceX(0)).force("y", d3.forceY(0))
      .on("tick.network", function () { if (!disposed && onTick) onTick(); })
      .on("end.network", function () { if (!disposed && onEnd) onEnd(); });
    function configure() {
      if (disposed) return;
      sim.velocityDecay(settings.damping);
      sim.force("link").distance(function (l) { return settings.distance + 9 * Math.sqrt(Math.max(l.source.deg, l.target.deg)); });
      sim.force("charge").strength(function (n) { return -settings.repulsion * Math.min(2400, 180 + 45 * n.deg); });
      sim.force("collide").radius(function (n) { return n.r + settings.collision; });
      sim.force("x").strength(settings.gravity);
      sim.force("y").strength(settings.gravity * Math.min(2, Math.max(1, w / Math.max(1, hgt))));
    }
    configure();
    return {
      configure: configure,
      resize: function (width, height) { w = width; hgt = height; configure(); },
      settle: function (ticks) { if (disposed) return; sim.stop().alpha(1); sim.tick(ticks); if (onTick) onTick(); },
      play: function () { if (disposed) return; paused = false; sim.alpha(Math.max(0.65, sim.alpha())).alphaTarget(0).restart(); },
      pause: function () { paused = true; sim.stop(); },
      reheat: function () { if (!disposed && !paused) sim.alpha(Math.max(0.5, sim.alpha())).restart(); },
      pin: function (node, x, y) { node.fx = node.x = x; node.fy = node.y = y; node.vx = node.vy = 0; },
      unpin: function (node) { node.fx = node.fy = null; },
      active: function () { return !disposed && !paused && sim.alpha() >= sim.alphaMin(); },
      dispose: function () { disposed = true; paused = true; sim.stop().on("tick.network", null).on("end.network", null); }
    };
  }
  UC.networkPhysics = physics;
  function radius(deg) { return Math.min(17, 4.5 + Math.sqrt(deg) * 1.9); }

  UC.views.network = {
    render: function (root, sub, s) {
      defaults(s); build();
      var db = UC.db, vis, tr = d3.zoomIdentity, hover = null, W = 0, H = 0, dpr = Math.max(1, window.devicePixelRatio || 1), colors = {};
      var engine = null, disposed = false, dragging = false, panning = false, expanded = false, resizeTimer = null;
      var motionBtn, motionStatus, pinCount, fullBtn;
      root.appendChild(h("div", { class: "view-head" }, h("h2", null, L("Network of people, companies and authorities", "Red de personas, empresas y autoridades")),
        h("p", null, L("Each line bundles the assertions that connect two parties: who owns, who holds office, who lent, who paid. A line means that some source states the link, not that the link is proven or improper. Select a node or a line to read the assertions and their sources.", "Cada línea agrupa las afirmaciones que conectan a dos partes: quién es dueño, quién ocupa un cargo, quién prestó, quién pagó. Una línea significa que alguna fuente afirma el vínculo, no que esté probado ni que sea indebido. Seleccione un nodo o una línea para leer las afirmaciones y sus fuentes."))));

      var side = h("div", { class: "net-side" }), stage = h("div", { class: "net-stage" }), panel = h("div", { class: "card net-panel", "aria-live": "polite" });
      var canvas = h("canvas", { role: "img", tabindex: "0" }), count = h("div", { class: "net-count" });
      var fitBtn = h("button", { type: "button", class: "btn sm", onclick: function () { fit(true); } }, L("Fit to view", "Ajustar a la vista"));
      var zin = h("button", { type: "button", class: "btn sm icon", "aria-label": L("Zoom in", "Acercar"), onclick: function () { d3.select(canvas).call(zoom.scaleBy, 1.4); } }, "+");
      var zout = h("button", { type: "button", class: "btn sm icon", "aria-label": L("Zoom out", "Alejar"), onclick: function () { d3.select(canvas).call(zoom.scaleBy, 1 / 1.4); } }, "−");
      motionBtn = h("button", { type: "button", class: "btn sm net-motion", onclick: function () { setMotion(!s.motion); } });
      fullBtn = h("button", { type: "button", class: "btn sm", onclick: toggleFullscreen }, L("Fullscreen", "Pantalla completa"));
      stage.appendChild(canvas); stage.appendChild(count); stage.appendChild(h("div", { class: "net-tools" }, motionBtn, zout, zin, fitBtn, fullBtn));
      var mid = h("div", { class: "stack" }, stage, legend());
      var shell = h("div", { class: "net net-interactive" }, side, mid, panel);
      root.appendChild(shell);

      /* ----- controls ----- */
      function refresh(relayout) { compute(relayout); controls(); drawPanel(); }
      function controls() {
        side.innerHTML = "";
        physicsControls();
        var ac = ui.autocomplete({ placeholder: L("Find a person or company", "Buscar persona o empresa"), items: function () { return ui.partyItems(); }, onPick: function (it) { s.sel = { type: "node", id: it.id }; s.focus = it.id; s.preset = null; KINDS.forEach(function (k) { s.kinds[k] = k !== "case"; }); refresh(true); } });
        side.appendChild(h("div", { class: "card stack" }, h("h3", null, L("Find and focus", "Buscar y enfocar")), ac,
          s.focus ? h("div", { class: "stack" }, h("div", { class: "small" }, L("Focused on ", "Enfocado en "), h("b", null, UC.short(s.focus))),
            h("div", { class: "row" }, ui.seg([{ v: 1, l: L("1 step", "1 paso") }, { v: 2, l: L("2 steps", "2 pasos") }], s.depth, function (v) { s.depth = v; refresh(true); }, L("Depth", "Profundidad")),
              h("button", { type: "button", class: "btn sm", onclick: function () { s.focus = null; refresh(true); } }, L("Clear focus", "Quitar enfoque")))) : h("p", { class: "small muted", style: "margin:0" }, L("Pick a party to see only its direct ties (one or two steps).", "Elija una parte para ver solo sus vínculos directos (uno o dos pasos)."))));
        var pbox = h("div", { class: "stack" });
        Object.keys(PRESETS).concat(["all"]).forEach(function (p) {
          var on = p === "all" ? !s.preset : s.preset === p;
          pbox.appendChild(h("button", { type: "button", class: "btn sm", "aria-pressed": String(on), style: "justify-content:flex-start;text-align:left", onclick: function () {
            s.preset = p === "all" ? null : p; s.focus = null; s.sel = null;
            var k = p === "all" ? { own: true, office: true, group: true, kin: true, loan: true, flow: true } : PRESETS[p].kinds;
            KINDS.forEach(function (x) { s.kinds[x] = !!k[x]; });
            refresh(true);
          } }, p === "all" ? L("Everything", "Todo") : presetLabel(p)));
        });
        side.appendChild(h("div", { class: "card stack" }, h("h3", null, L("Presets", "Vistas predefinidas")), pbox));
        var kinds = h("div", { class: "checks" });
        KINDS.forEach(function (k) {
          var n = G.edges.filter(function (e) { return e.kind === k; }).length;
          if (!n) return;
          var cb = h("input", { type: "checkbox" }); cb.checked = !!s.kinds[k];
          cb.addEventListener("change", function () { s.kinds[k] = cb.checked; refresh(true); });
          kinds.appendChild(h("label", null, cb, edgeSample(k), h("span", null, kindLabel(k)), h("span", { class: "n" }, n)));
        });
        var types = h("div", { class: "checks" });
        ["Person", "Organisation", "Authority"].forEach(function (t) {
          var cb = h("input", { type: "checkbox" }); cb.checked = !!s.types[t];
          cb.addEventListener("change", function () { s.types[t] = cb.checked; refresh(true); });
          types.appendChild(h("label", null, cb, nodeSample(t), h("span", null, UC.enumLabel(t))));
        });
        side.appendChild(h("div", { class: "card stack" }, h("h3", null, L("Filters", "Filtros")),
          h("fieldset", null, h("legend", null, L("Voice", "Voz")), ui.voicePills(s.voices, function () { refresh(true); })),
          h("fieldset", null, h("legend", null, L("Source tier", "Nivel de fuente")), ui.tierPills(s.tiers, function () { refresh(true); })),
          h("fieldset", null, h("legend", null, L("Reading confidence", "Confianza de lectura")), ui.confPills(s.conf, function () { refresh(true); })),
          h("fieldset", null, h("legend", null, L("Kind of link", "Tipo de vínculo")), kinds),
          h("fieldset", null, h("legend", null, L("Kind of party", "Tipo de parte")), types)));
      }
      function physicsControls() {
        motionStatus = h("span", { class: "net-motion-status", role: "status" });
        pinCount = h("span", { class: "small muted" });
        var box = h("details", { class: "card net-physics", open: "" },
          h("summary", null, L("Layout controls", "Controles del grafo"), motionStatus));
        var body = h("div", { class: "net-physics-body" });
        [
          ["gravity", L("Gravity", "Gravedad"), 0, 0.2, 0.005, function (v) { return Math.round(v * 1000); }],
          ["repulsion", L("Repulsion", "Repulsión"), 0, 3, 0.05, function (v) { return v.toFixed(2) + "×"; }],
          ["distance", L("Link distance", "Distancia de vínculos"), 20, 220, 5, Math.round],
          ["collision", L("Node spacing", "Separación de nodos"), 0, 45, 1, Math.round],
          ["damping", L("Damping", "Amortiguación"), 0.1, 0.85, 0.05, function (v) { return Math.round(v * 100) + "%"; }]
        ].forEach(function (def) {
          var output = h("output", null, def[5](s.physics[def[0]]));
          var input = h("input", { type: "range", min: def[2], max: def[3], step: def[4], value: s.physics[def[0]], "aria-label": def[1] });
          input.addEventListener("input", function () {
            s.physics[def[0]] = Number(input.value); output.textContent = def[5](s.physics[def[0]]);
            if (engine) { engine.configure(); engine.reheat(); } updateMotion();
          });
          body.appendChild(h("label", { class: "net-slider" }, h("span", null, def[1], output), input));
        });
        var switches = h("div", { class: "net-display-options" });
        [["labels", L("Labels", "Etiquetas")], ["images", L("Portraits and logos", "Retratos y logos")]].forEach(function (item) {
          var input = h("input", { type: "checkbox" }); input.checked = s[item[0]];
          input.addEventListener("change", function () {
            s[item[0]] = input.checked;
            if (item[0] === "images") { vis.nodes.forEach(function (n) { n.r = nodeRadius(n); }); engine.configure(); engine.reheat(); }
            draw();
          });
          switches.appendChild(h("label", null, input, item[1]));
        });
        body.appendChild(switches);
        body.appendChild(h("div", { class: "row" },
          h("button", { type: "button", class: "btn sm", onclick: function () {
            if (engine) engine.dispose(); engine = null;
            s.pos = {}; s.pins = {}; compute(true); drawPanel(); updateMotion();
          } }, L("Reset layout", "Reiniciar posiciones")),
          h("button", { type: "button", class: "btn sm", onclick: function () {
            s.pins = {}; vis.nodes.forEach(function (n) { engine.unpin(n); }); engine.reheat(); drawPanel(); draw(); updateMotion();
          } }, L("Unpin all", "Soltar todos"))));
        body.appendChild(pinCount);
        body.appendChild(h("p", { class: "small muted net-control-help" }, L("Drag a node to pin it. Double-click it to release it. Drag the background to pan. Paused layouts keep still while you adjust the controls; press Play to apply the forces.", "Arrastre un nodo para fijarlo. Haga doble clic para soltarlo. Arrastre el fondo para desplazar la vista. En pausa, el grafo permanece quieto al ajustar los controles; pulse Reproducir para aplicar las fuerzas.")));
        box.appendChild(body); side.appendChild(box); updateMotion();
      }
      function updateMotion() {
        motionBtn.textContent = s.motion ? L("Pause", "Pausa") : L("Play", "Reproducir");
        motionBtn.setAttribute("aria-pressed", String(s.motion));
        motionBtn.setAttribute("aria-label", s.motion ? L("Pause graph movement", "Pausar movimiento del grafo") : L("Start graph movement", "Iniciar movimiento del grafo"));
        if (motionStatus) motionStatus.textContent = !s.motion ? L("Paused", "En pausa") : engine && engine.active() ? L("Moving", "En movimiento") : L("Settled", "Estable");
        if (pinCount) pinCount.textContent = Object.keys(s.pins).length + L(" pinned nodes", " nodos fijados");
      }
      function setMotion(value) {
        s.motion = value;
        if (engine) { if (value && !document.hidden) engine.play(); else engine.pause(); }
        updateMotion();
      }
      function nodeRadius(n) { return s.images && UC.media && UC.media.get(n.id) ? Math.max(22, radius(n.deg)) : radius(n.deg); }
      function savePositions() { if (vis) vis.nodes.forEach(function (n) { s.pos[n.id] = { x: n.x, y: n.y }; }); }
      function togglePin(id) {
        var n = nodeById[id]; if (!n) return;
        if (s.pins[id]) { delete s.pins[id]; engine.unpin(n); }
        else { s.pins[id] = { x: n.x, y: n.y }; engine.pin(n, n.x, n.y); }
        engine.reheat(); savePositions(); updateMotion(); drawPanel(); draw();
      }
      function fullscreenChanged() {
        if (disposed) return;
        var on = document.fullscreenElement === shell || expanded;
        fullBtn.textContent = on ? L("Exit fullscreen", "Salir de pantalla completa") : L("Fullscreen", "Pantalla completa");
        fullBtn.setAttribute("aria-pressed", String(on));
        size(); fit(false);
      }
      function toggleFullscreen() {
        if (document.fullscreenElement === shell) { document.exitFullscreen(); return; }
        if (expanded) { expanded = false; shell.classList.remove("net-expanded"); fullscreenChanged(); return; }
        function fallback() { if (!disposed) { expanded = true; shell.classList.add("net-expanded"); fullscreenChanged(); } }
        if (shell.requestFullscreen) { shell.requestFullscreen().catch(fallback); } else fallback();
      }
      function nodeSample(t) {
        var d = t === "Person" ? "<circle cx='8' cy='8' r='5.5'/>" : t === "Organisation" ? "<rect x='2.5' y='2.5' width='11' height='11' rx='2.5'/>" : "<path d='M8 1.5L14.5 8L8 14.5L1.5 8z'/>";
        return h("span", { html: "<svg width='16' height='16' viewBox='0 0 16 16' aria-hidden='true' fill='none' stroke='currentColor' stroke-width='1.6'>" + d + "</svg>", style: "display:inline-flex" });
      }
      function edgeSample(k) {
        var st = STYLE[k];
        return h("span", { html: "<svg width='26' height='10' viewBox='0 0 26 10' aria-hidden='true'><line x1='1' y1='5' x2='" + (st.arrow ? 19 : 25) + "' y2='5' stroke='var(" + st.tok + ")' stroke-width='" + Math.max(1.6, st.w) + "' stroke-dasharray='" + st.dash.join(" ") + "'/>" + (st.arrow ? "<path d='M18 1.5L25 5L18 8.5z' fill='var(" + st.tok + ")'/>" : "") + "</svg>", style: "display:inline-flex" });
      }
      function legend() {
        var lg = h("div", { class: "legend" });
        ["Person", "Organisation", "Authority"].forEach(function (t) { lg.appendChild(h("span", null, nodeSample(t), UC.enumLabel(t))); });
        lg.appendChild(h("span", null, h("span", { html: "<svg width='16' height='16' viewBox='0 0 16 16' aria-hidden='true'><rect x='2.5' y='2.5' width='11' height='11' rx='2.5' fill='var(--soft)' stroke='var(--out)' stroke-width='2'/></svg>", style: "display:inline-flex" }), L("Borrower of Ueno Bank", "Prestataria de Ueno Bank")));
        KINDS.forEach(function (k) { lg.appendChild(h("span", null, edgeSample(k), kindLabel(k))); });
        lg.appendChild(h("span", null, h("span", { html: "<svg width='26' height='10' viewBox='0 0 26 10' aria-hidden='true'><line x1='1' y1='5' x2='25' y2='5' stroke='var(--back)' stroke-width='1.2' stroke-dasharray='3 3'/></svg>", style: "display:inline-flex" }), L("Flow with no stated amount", "Flujo sin monto indicado")));
        return h("div", { class: "fig" }, lg, h("p", { class: "small muted", style: "margin:6px 0 0;max-width:none" }, L("Node size grows with the number of visible links. Drag a node to pin it; drag the background to pan. Scroll or pinch to zoom. A small square marks a pinned node. With the canvas focused: Space pauses movement, F fits the view, and arrow keys move the selected node. The graph has no shared-address or shared-operator assertions; kinship appears only where the record states it.", "El tamaño del nodo crece con el número de vínculos visibles. Arrastre un nodo para fijarlo y el fondo para desplazar la vista. Use la rueda o pellizque para acercar. Un cuadrado marca los nodos fijados. Con el lienzo enfocado: Espacio pausa el movimiento, F ajusta la vista y las flechas mueven el nodo seleccionado. El grafo no contiene afirmaciones de domicilio u operador compartido; el parentesco aparece solo donde el acta lo afirma.")));
      }

      /* ----- compute + draw ----- */
      var nodeById = {}, adj = {};
      function compute(relayout) {
        if (disposed) return;
        if (engine) { engine.dispose(); savePositions(); }
        vis = visible(s);
        var fresh = vis.nodes.some(function (n) { return !s.pos[n.id]; });
        nodeById = {}; adj = {};
        vis.nodes.forEach(function (n, i) {
          var p = s.pos[n.id], pin = s.pins[n.id], a = i * 2.39996, r = 20 * Math.sqrt(i + 0.5);
          n.x = pin ? pin.x : p ? p.x : Math.cos(a) * r; n.y = pin ? pin.y : p ? p.y : Math.sin(a) * r;
          if (pin) { n.fx = n.x; n.fy = n.y; }
          n.r = nodeRadius(n); nodeById[n.id] = n;
        });
        var pairCount = {};
        vis.edges.forEach(function (e) {
          e.s = nodeById[e.source]; e.t = nodeById[e.target];
          var k = e.source < e.target ? e.source + "|" + e.target : e.target + "|" + e.source;
          e.slot = pairCount[k] = (pairCount[k] || 0) + 1; e.pair = k;
          (adj[e.source] = adj[e.source] || {})[e.target] = 1; (adj[e.target] = adj[e.target] || {})[e.source] = 1;
        });
        vis.edges.forEach(function (e) { e.of = pairCount[e.pair]; });
        if (s.sel && s.sel.type === "node" && !nodeById[s.sel.id]) { /* keep panel, node hidden by filters */ }
        if (s.sel && s.sel.type === "edge" && !vis.edges.some(function (e) { return e.id === s.sel.id; })) s.sel = null;
        var asserts = 0; vis.edges.forEach(function (e) { asserts += e.shown.length; });
        count.textContent = vis.nodes.length + L(" parties · ", " partes · ") + vis.edges.length + L(" links · ", " vínculos · ") + asserts + L(" assertions", " afirmaciones");
        canvas.setAttribute("aria-label", L("Network graph: ", "Grafo de red: ") + count.textContent + L(". Use the search box and the side panel to explore it by keyboard.", ". Use el buscador y el panel lateral para explorarlo con teclado."));
        engine = physics(vis.nodes, vis.edges, s.physics, W || 900, H || 600, function () { savePositions(); draw(); }, updateMotion);
        // Settle new layouts before showing them, especially for reduced-motion users.
        if (fresh) engine.settle(s.motion ? 100 : 220);
        savePositions();
        if (relayout) fit(false); else draw();
        if (s.motion && !document.hidden) engine.play();
        updateMotion();
      }
      function size() {
        if (disposed) return;
        var r = stage.getBoundingClientRect();
        W = Math.max(200, r.width); H = Math.max(200, r.height);
        canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
        if (engine) engine.resize(W, H);
      }
      function fit(animate) {
        if (!vis || !vis.nodes.length) { draw(); return; }
        var x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
        vis.nodes.forEach(function (n) { x0 = Math.min(x0, n.x - 30); x1 = Math.max(x1, n.x + 30); y0 = Math.min(y0, n.y - 20); y1 = Math.max(y1, n.y + 34); });
        var k = Math.min(2.2, 0.94 * Math.min(W / Math.max(1, x1 - x0), H / Math.max(1, y1 - y0)));
        var t = d3.zoomIdentity.translate(W / 2 - k * (x0 + x1) / 2, H / 2 - k * (y0 + y1) / 2).scale(k);
        d3.select(canvas).call(zoom.transform, t);
      }
      function readColors() {
        ["--card", "--ink", "--muted", "--rule", "--soft", "--out", "--back", "--own", "--kin", "--grp", "--bad", "--paper", "--focus", "--rule-strong"].forEach(function (t) { colors[t] = UC.token(t); });
      }
      function ends(e) {
        var dx = e.t.x - e.s.x, dy = e.t.y - e.s.y, len = Math.sqrt(dx * dx + dy * dy) || 1, off = (e.slot - (e.of + 1) / 2) * 5 / Math.max(0.6, tr.k);
        var nx = -dy / len * off, ny = dx / len * off;
        return { x1: e.s.x + nx, y1: e.s.y + ny, x2: e.t.x + nx, y2: e.t.y + ny, ux: dx / len, uy: dy / len, len: len };
      }
      function draw() {
        if (disposed || !vis) return;
        var ctx = canvas.getContext("2d"), selNode = s.sel && s.sel.type === "node" ? s.sel.id : null, selEdge = s.sel && s.sel.type === "edge" ? s.sel.id : null;
        var hi = hover && hover.type === "node" ? hover.id : selNode;
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        ctx.clearRect(0, 0, W, H);
        ctx.save(); ctx.translate(tr.x, tr.y); ctx.scale(tr.k, tr.k);
        var ik = 1 / tr.k;
        vis.edges.forEach(function (e) {
          var st = STYLE[e.kind], p = ends(e), hot = e.id === selEdge || (hover && hover.type === "edge" && hover.id === e.id) || (hi && (e.source === hi || e.target === hi));
          ctx.globalAlpha = hi || selEdge ? (hot ? 1 : 0.12) : 0.62;
          ctx.strokeStyle = colors[st.tok]; ctx.fillStyle = colors[st.tok];
          ctx.lineWidth = (st.w + (hot ? 1.2 : 0)) * ik * Math.min(1.6, Math.max(1, Math.sqrt(tr.k)));
          ctx.setLineDash((e.noAmount ? [3, 3] : st.dash).map(function (d) { return d * ik; }));
          var ex = p.x2 - p.ux * (e.t.r + (st.arrow ? 5 * ik : 0)), ey = p.y2 - p.uy * (e.t.r + (st.arrow ? 5 * ik : 0));
          ctx.beginPath(); ctx.moveTo(p.x1 + p.ux * e.s.r, p.y1 + p.uy * e.s.r); ctx.lineTo(ex, ey); ctx.stroke();
          if (st.arrow && p.len > e.s.r + e.t.r + 8) {
            var a = 6.5 * ik, tx = p.x2 - p.ux * e.t.r, ty = p.y2 - p.uy * e.t.r;
            ctx.setLineDash([]); ctx.beginPath(); ctx.moveTo(tx, ty); ctx.lineTo(tx - p.ux * a * 1.5 - p.uy * a * 0.6, ty - p.uy * a * 1.5 + p.ux * a * 0.6); ctx.lineTo(tx - p.ux * a * 1.5 + p.uy * a * 0.6, ty - p.uy * a * 1.5 - p.ux * a * 0.6); ctx.closePath(); ctx.fill();
          }
        });
        ctx.setLineDash([]);
        vis.nodes.forEach(function (n) {
          var p = UC.db.byId[n.id], isB = !!UC.db.borrowers[n.id], sel = n.id === selNode, near = hi && (n.id === hi || (adj[hi] && adj[hi][n.id]));
          ctx.globalAlpha = hi && !near ? 0.25 : 1;
          ctx.fillStyle = isB ? colors["--soft"] : colors["--card"];
          ctx.strokeStyle = sel ? colors["--focus"] : isB ? colors["--out"] : n.id === "ucr:org/ueno-bank" ? colors["--ink"] : colors["--own"];
          ctx.lineWidth = (sel ? 3.2 : isB || n.id === "ucr:org/ueno-bank" ? 2.2 : 1.4) * Math.max(ik, 0.6);
          if (p.isStub) ctx.setLineDash([3 * ik, 2 * ik]);
          ctx.beginPath();
          if (n.type === "Person") ctx.arc(n.x, n.y, n.r, 0, Math.PI * 2);
          else if (n.type === "Authority") { var q = n.r * 1.25; ctx.moveTo(n.x, n.y - q); ctx.lineTo(n.x + q, n.y); ctx.lineTo(n.x, n.y + q); ctx.lineTo(n.x - q, n.y); ctx.closePath(); }
          else { var r = n.r, c = Math.min(4, r / 2); roundRect(ctx, n.x - r, n.y - r, 2 * r, 2 * r, c); }
          ctx.fill();
          if (s.images && UC.media) UC.media.draw(ctx, n.id, n.x, n.y, n.r, draw);
          ctx.stroke(); ctx.setLineDash([]);
          if (s.pins[n.id]) {
            ctx.fillStyle = colors["--focus"]; ctx.fillRect(n.x + n.r - 3 * ik, n.y - n.r - 3 * ik, 6 * ik, 6 * ik);
          }
        });
        ctx.restore();
        /* labels in screen space with greedy collision avoidance */
        ctx.globalAlpha = 1;
        if (!s.labels) return;
        var order = vis.nodes.slice().sort(function (a, b) { return pri(b) - pri(a); }), boxes = [], fs = 12;
        function pri(n) { return (n.id === selNode ? 1e6 : 0) + (hover && hover.id === n.id ? 5e5 : 0) + (hi && adj[hi] && adj[hi][n.id] ? 1e4 : 0) + n.deg; }
        ctx.font = "500 " + fs + "px " + (getComputedStyle(document.body).fontFamily || "sans-serif");
        ctx.textAlign = "center"; ctx.textBaseline = "top";
        var limit = tr.k < 0.5 ? 18 : tr.k < 0.8 ? 45 : 400;
        order.forEach(function (n, i) {
          var forced = pri(n) >= 1e4;
          if (!forced && (i > limit || (hi && true))) { if (!forced && hi) return; if (i > limit) return; }
          var sx = n.x * tr.k + tr.x, sy = n.y * tr.k + tr.y + n.r * tr.k + 3;
          if (sx < -60 || sx > W + 60 || sy < -20 || sy > H + 20) return;
          var text = UC.short(n.id); if (text.length > 28) text = text.slice(0, 26) + "…";
          var w = ctx.measureText(text).width + 6, b = { x: sx - w / 2, y: sy, w: w, h: fs + 3 };
          if (!forced) for (var j = 0; j < boxes.length; j++) { var o = boxes[j]; if (b.x < o.x + o.w && b.x + b.w > o.x && b.y < o.y + o.h && b.y + b.h > o.y) return; }
          boxes.push(b);
          ctx.fillStyle = colors["--card"]; ctx.globalAlpha = 0.82; ctx.fillRect(b.x, b.y, b.w, b.h);
          ctx.globalAlpha = 1; ctx.fillStyle = colors["--ink"]; ctx.fillText(text, sx, sy + 1);
        });
      }
      function roundRect(ctx, x, y, w, hh, r) { ctx.moveTo(x + r, y); ctx.lineTo(x + w - r, y); ctx.quadraticCurveTo(x + w, y, x + w, y + r); ctx.lineTo(x + w, y + hh - r); ctx.quadraticCurveTo(x + w, y + hh, x + w - r, y + hh); ctx.lineTo(x + r, y + hh); ctx.quadraticCurveTo(x, y + hh, x, y + hh - r); ctx.lineTo(x, y + r); ctx.quadraticCurveTo(x, y, x + r, y); ctx.closePath(); }

      function pick(ev) {
        if (!vis) return null;
        var r = canvas.getBoundingClientRect(), x = (ev.clientX - r.left - tr.x) / tr.k, y = (ev.clientY - r.top - tr.y) / tr.k, best = null, bd = Infinity;
        vis.nodes.forEach(function (n) { var d = Math.hypot(n.x - x, n.y - y) - n.r; if (d < 6 / tr.k && d < bd) { bd = d; best = { type: "node", id: n.id }; } });
        if (best) return best;
        bd = 6 / tr.k;
        vis.edges.forEach(function (e) {
          var p = ends(e), t = Math.max(0, Math.min(1, ((x - p.x1) * (p.x2 - p.x1) + (y - p.y1) * (p.y2 - p.y1)) / (p.len * p.len)));
          var d = Math.hypot(x - (p.x1 + t * (p.x2 - p.x1)), y - (p.y1 + t * (p.y2 - p.y1)));
          if (d < bd) { bd = d; best = { type: "edge", id: e.id }; }
        });
        return best;
      }
      var zoom = d3.zoom().scaleExtent([0.15, 6]).filter(function (ev) {
        if (ev.button || (ev.ctrlKey && ev.type !== "wheel")) return false;
        if (ev.type === "wheel") return true;
        if (ev.touches && ev.touches.length > 1) return !dragging;
        var p = pick(ev.touches ? ev.touches[0] : ev);
        return !p || p.type !== "node";
      }).on("start.network", function (ev) { panning = !!(ev.sourceEvent && ev.sourceEvent.type === "mousedown"); })
        .on("zoom", function (ev) { tr = ev.transform; draw(); })
        .on("end.network", function () { panning = false; });
      d3.select(canvas).call(zoom).on("dblclick.zoom", null);
      var drag = d3.drag().container(canvas).clickDistance(5).subject(function (ev) {
        var source = ev.sourceEvent, point = source.changedTouches ? source.changedTouches[0] : source, p = pick(point);
        if (!p || p.type !== "node") return null;
        var n = nodeById[p.id];
        return { x: n.x * tr.k + tr.x, y: n.y * tr.k + tr.y, node: n, startX: n.x, startY: n.y, pinned: !!s.pins[n.id], moved: false };
      }).on("start.network", function (ev) {
        dragging = true; UC.tip.hide(); canvas.style.cursor = "grabbing";
        var n = ev.subject.node; engine.pin(n, n.x, n.y);
        s.sel = { type: "node", id: n.id }; drawPanel(); draw();
      }).on("drag.network", function (ev) {
        var n = ev.subject.node, x = (ev.x - tr.x) / tr.k, y = (ev.y - tr.y) / tr.k;
        ev.subject.moved = ev.subject.moved || Math.hypot(x - ev.subject.startX, y - ev.subject.startY) * tr.k > 3;
        engine.pin(n, x, y); engine.reheat(); savePositions(); draw();
      }).on("end.network", function (ev) {
        dragging = false; canvas.style.cursor = "grab";
        var n = ev.subject.node;
        if (ev.subject.moved || ev.subject.pinned) s.pins[n.id] = { x: n.x, y: n.y };
        else engine.unpin(n);
        savePositions(); updateMotion(); drawPanel(); draw();
      });
      d3.select(canvas).call(drag);
      canvas.addEventListener("mousemove", function (ev) {
        if (dragging || disposed) return;
        var p = pick(ev), changed = (p && p.id) !== (hover && hover.id);
        hover = p; canvas.style.cursor = p ? "pointer" : "grab";
        if (p) {
          var html;
          if (p.type === "node") html = "<b>" + UC.esc(UC.label(p.id)) + "</b><span class='t2'>" + UC.esc(UC.enumLabel(UC.db.byId[p.id]["@type"][0])) + " · " + nodeById[p.id].deg + UC.esc(L(" visible links", " vínculos visibles")) + "</span>";
          else { var e = vis.edges.filter(function (x) { return x.id === p.id; })[0]; html = "<b>" + UC.esc(UC.short(e.source) + (STYLE[e.kind].arrow ? " → " : " — ") + UC.short(e.target)) + "</b><span class='t2'>" + UC.esc(kindLabel(e.kind)) + " · " + e.shown.length + UC.esc(L(" assertions", " afirmaciones")) + "</span>"; }
          UC.tip.show(html, ev.clientX, ev.clientY);
        } else UC.tip.hide();
        if (changed) draw();
      });
      canvas.addEventListener("mouseleave", function () { hover = null; UC.tip.hide(); draw(); });
      canvas.addEventListener("click", function (ev) { if (ev.defaultPrevented || disposed) return; var p = pick(ev); s.sel = p; drawPanel(); draw(); });
      canvas.addEventListener("dblclick", function (ev) { var p = pick(ev); if (p && p.type === "node") { ev.preventDefault(); togglePin(p.id); } });
      canvas.addEventListener("keydown", function (ev) {
        if (ev.key === " ") { ev.preventDefault(); setMotion(!s.motion); }
        else if (ev.key.toLowerCase() === "f") { ev.preventDefault(); fit(false); }
        else if (ev.key === "+" || ev.key === "=") { ev.preventDefault(); d3.select(canvas).call(zoom.scaleBy, 1.4); }
        else if (ev.key === "-") { ev.preventDefault(); d3.select(canvas).call(zoom.scaleBy, 1 / 1.4); }
        else if (/^Arrow/.test(ev.key) && s.sel && s.sel.type === "node" && nodeById[s.sel.id]) {
          ev.preventDefault(); var n = nodeById[s.sel.id], step = (ev.shiftKey ? 30 : 10) / tr.k;
          var x = n.x + (ev.key === "ArrowRight" ? step : ev.key === "ArrowLeft" ? -step : 0);
          var y = n.y + (ev.key === "ArrowDown" ? step : ev.key === "ArrowUp" ? -step : 0);
          engine.pin(n, x, y); s.pins[n.id] = { x: x, y: y }; engine.reheat(); savePositions(); updateMotion(); drawPanel(); draw();
        }
      });

      /* ----- side panel ----- */
      function drawPanel() {
        panel.innerHTML = "";
        if (!s.sel) {
          panel.appendChild(h("h3", null, L("Nothing selected", "Nada seleccionado")));
          panel.appendChild(h("p", { class: "small muted" }, L("Select a node to read every assertion about that party, or a line to read the assertions behind the link. Each row opens its provenance.", "Seleccione un nodo para leer todas las afirmaciones sobre esa parte, o una línea para leer las afirmaciones detrás del vínculo. Cada fila abre su procedencia.")));
          var top = vis.nodes.slice().sort(function (a, b) { return b.deg - a.deg; }).slice(0, 14), tb = h("div", { class: "row" });
          top.forEach(function (n) { tb.appendChild(h("button", { type: "button", class: "chip party", onclick: function () { s.sel = { type: "node", id: n.id }; drawPanel(); draw(); } }, UC.short(n.id))); });
          panel.appendChild(h("h4", null, L("Most connected in this view", "Más conectados en esta vista"))); panel.appendChild(tb);
          return;
        }
        if (s.sel.type === "edge") {
          var e = vis.edges.filter(function (x) { return x.id === s.sel.id; })[0];
          if (!e) { s.sel = null; return drawPanel(); }
          panel.appendChild(h("div", { class: "eyebrow" }, kindLabel(e.kind)));
          panel.appendChild(h("h3", { style: "font-size:17px" }, UC.label(e.source) + (STYLE[e.kind].arrow ? " → " : " — ") + UC.label(e.target)));
          panel.appendChild(h("div", { class: "row", style: "margin:6px 0" }, ui.party(e.source), ui.party(e.target)));
          panel.appendChild(ui.voiceCount(e.shown));
          if (e.kind === "flow" || e.kind === "loan") panel.appendChild(h("p", { class: "small muted", style: "margin:6px 0 0" }, L("Rows that report the same operation are folded into one item. Amounts are not added.", "Las filas que informan la misma operación se pliegan en un ítem. Los montos no se suman.")));
          panel.appendChild(ui.paged(e.shown.slice().sort(UC.byDate), 30, function (part) { return ui.alist(part); }));
          return;
        }
        var id = s.sel.id, p = db.byId[id], claims = (db.byParty[id] || []).filter(function (n) { return n["@type"][0] !== "PartyDescription"; });
        panel.appendChild(h("div", { class: "eyebrow" }, UC.enumLabel(p["@type"][0]) + (db.borrowers[id] ? " · " + L("borrower of Ueno Bank", "prestataria de Ueno Bank") : "")));
        panel.appendChild(h("h3", { style: "font-size:18px;font-family:var(--display)" }, UC.label(id)));
        var photo = UC.media && UC.media.card(id); if (photo) panel.appendChild(photo);
        if (p.business) panel.appendChild(h("p", { class: "small", style: "margin:4px 0" }, UC.tx(p.business)));
        if (p.description) panel.appendChild(h("p", { class: "small", style: "margin:4px 0" }, UC.tx(p.description)));
        var ds = db.descOf[id] || [];
        if (ds.length) { var sb = h("div", { class: "row small muted" }, L("Described by:", "Descrito por:")); ds.forEach(function (d) { sb.appendChild(prov.src(d)); }); panel.appendChild(sb); }
        panel.appendChild(h("div", { class: "row", style: "margin:8px 0" },
          nodeById[id] ? h("button", { type: "button", class: "btn sm", "aria-pressed": String(!!s.pins[id]), onclick: function () { togglePin(id); } }, s.pins[id] ? L("Unpin node", "Soltar nodo") : L("Pin node", "Fijar nodo")) : null,
          h("button", { type: "button", class: "btn sm", "aria-pressed": String(s.focus === id), onclick: function () { s.focus = s.focus === id ? null : id; if (s.focus) { s.preset = null; KINDS.forEach(function (k) { s.kinds[k] = k !== "case"; }); } refresh(true); } }, L("Focus on its ties", "Enfocar sus vínculos")),
          h("button", { type: "button", class: "btn sm", onclick: function () { UC.go("people", { sel: id }); } }, L("Full profile", "Ficha completa"))));
        var nb = Object.keys(adj[id] || {});
        if (nb.length) {
          var box = h("div", { class: "row" });
          nb.sort(function (a, b) { return UC.short(a).localeCompare(UC.short(b)); }).forEach(function (o) { box.appendChild(h("button", { type: "button", class: "chip party", onclick: function () { s.sel = { type: "node", id: o }; drawPanel(); draw(); } }, UC.short(o))); });
          panel.appendChild(h("h4", { style: "margin-top:6px" }, L("Linked in this view", "Vinculados en esta vista") + " (" + nb.length + ")")); panel.appendChild(box);
        }
        panel.appendChild(h("h4", { style: "margin-top:10px" }, L("Every assertion about this party", "Todas las afirmaciones sobre esta parte") + " (" + claims.length + ")"));
        panel.appendChild(ui.voiceCount(claims));
        panel.appendChild(ui.agroups(claims, { openFirst: false }));
      }

      readColors(); size(); controls(); compute(true); drawPanel();
      var ro = null, onResize = function () { clearTimeout(resizeTimer); resizeTimer = setTimeout(function () { if (!disposed) { size(); draw(); } }, 80); };
      function onVisibility() { if (engine) { if (document.hidden) engine.pause(); else if (s.motion) engine.play(); } updateMotion(); }
      function onEscape(ev) { if (ev.key === "Escape" && expanded) { expanded = false; shell.classList.remove("net-expanded"); fullscreenChanged(); } }
      if (window.ResizeObserver) { ro = new ResizeObserver(onResize); ro.observe(stage); } else window.addEventListener("resize", onResize);
      document.addEventListener("visibilitychange", onVisibility);
      document.addEventListener("fullscreenchange", fullscreenChanged);
      document.addEventListener("keydown", onEscape);
      UC.onLeave = function () {
        disposed = true; savePositions(); if (engine) engine.dispose(); clearTimeout(resizeTimer);
        if (ro) ro.disconnect(); else window.removeEventListener("resize", onResize);
        document.removeEventListener("visibilitychange", onVisibility);
        document.removeEventListener("fullscreenchange", fullscreenChanged);
        document.removeEventListener("keydown", onEscape);
        d3.select(canvas).on(".zoom", null).on(".drag", null).interrupt();
        // d3 installs window listeners during an active mouse gesture.
        if (dragging) d3.select(window).on(".drag", null);
        if (panning) d3.select(window).on(".zoom", null);
        if (dragging || panning) d3.dragEnable(window, false);
        if (document.fullscreenElement === shell) document.exitFullscreen().catch(function () {});
        shell.classList.remove("net-expanded"); UC.tip.hide();
      };
    }
  };
})();
