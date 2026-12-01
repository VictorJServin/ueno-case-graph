/* versions.js - "Rey's version", "Gustale's version" and "Comparison": what two charged former officers of the bank
   told prosecutors, topic by topic, and where the two accounts differ. Reads data/versions.json (optional).
   Both statements are unverified accounts by suspects; the page shows them side by side and does not say who is right.
   Both men get the same layout, colour weight and wording. Every point carries chips to the graph rows it rests on. */
(function () {
  "use strict";
  var UC = window.UC, h = UC.h, L = UC.L, prov = UC.prov;
  var WHO = ["rey", "gustale"];
  var SHORT = { rey: "Rey", gustale: "Gustale" };
  function px(o, base) { return UC.px(o, base); }
  function day(d) { if (!d) return L("no date", "sin fecha"); return UC.fmt.dateStr(d, d.length === 4 ? "year" : d.length === 7 ? "month" : "day"); }
  function fullName(d, who) { var r = (d.records || {})[who]; return (r && r.name) || SHORT[who]; }
  /** Topic id as it survives the hash router (lower case, letters, digits and dashes only). */
  function slug(id) { return String(id == null ? "" : id).toLowerCase().replace(/[^a-z0-9-]/g, ""); }
  function points(t, who) { var s = t && t[who]; return s && Array.isArray(s.points) ? s.points.filter(function (p) { return p && (p.en || p.es); }) : []; }
  function topics(d) { return (d.topics || []).filter(function (t) { return t && t.id != null; }); }

  /* ---------- relation badges: a shape and a text label, colour only reinforces ---------- */
  var REL = {
    contradict: ["Contradict", "Se contradicen", "The two accounts contradict each other", "Las dos versiones se contradicen", "M2 5h10M2 9h10M10 2L4 12"],
    partial: ["Partly differ", "Difieren en parte", "The two accounts partly differ", "Las dos versiones difieren en parte", "M2 5h10M2 9h3.5M8.5 9H12"],
    agree: ["Agree", "Coinciden", "The two accounts agree", "Las dos versiones coinciden", "M2 5h10M2 9h10"],
    only_rey: ["Only Rey", "Solo Rey", "Only Rey addresses this", "Solo Rey lo aborda", "M1.5 4h4.5v6h-4.5z|M8 4h4.5v6h-4.5z"],
    only_gustale: ["Only Gustale", "Solo Gustale", "Only Gustale addresses this", "Solo Gustale lo aborda", "M8 4h4.5v6h-4.5z|M1.5 4h4.5v6h-4.5z"]
  };
  var RELS = ["contradict", "partial", "agree", "only_rey", "only_gustale"];
  function relOf(t) {
    if (REL[t.relation]) return t.relation;
    var a = points(t, "rey").length, b = points(t, "gustale").length;   // unknown code: fall back to what the data shows
    return a && !b ? "only_rey" : b && !a ? "only_gustale" : "partial";
  }
  function relGlyph(rel) {
    var d = REL[rel][4], p = d.split("|");
    if (p.length === 2) return '<svg class="glyph" viewBox="0 0 14 14" aria-hidden="true"><path d="' + p[0] + '" fill="currentColor" stroke="currentColor" stroke-width="1.4"/><path d="' + p[1] + '" fill="none" stroke="currentColor" stroke-width="1.4"/></svg>';
    return '<svg class="glyph" viewBox="0 0 14 14" aria-hidden="true"><path d="' + d + '" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';
  }
  function relLabel(rel, long) { var r = REL[rel]; return long ? L(r[2], r[3]) : L(r[0], r[1]); }
  function relBadge(rel, long) { return h("span", { class: "badge ver-rel rel-" + rel, html: relGlyph(rel) + UC.esc(relLabel(rel, long)) }); }

  /* ---------- shared pieces ---------- */
  function missing(root) {
    root.appendChild(h("div", { class: "empty" }, L("The statements file (data/versions.json) is not available in this build.", "El archivo de declaraciones (data/versions.json) no está disponible en esta versión.")));
  }
  function text(p) { return UC.lang === "es" ? (p.es || p.en || "") : (p.en || p.es || ""); }
  /** One point of a statement: the summary, the page it is on, an optional short quote in the original language, and its rows. */
  function pointEl(p) {
    var li = h("li", { class: "ver-pt" }, h("span", null, text(p)));
    var q = p.quote ? String(p.quote).replace(/^["“”«\s]+|["“”»\s]+$/g, "") : "";
    if (q) li.appendChild(h("blockquote", { class: "ver-quote", lang: "es" }, "“" + q + "”"));
    var meta = h("div", { class: "small ver-meta" });
    if (p.page) meta.appendChild(h("span", { class: "tag" }, String(p.page)));
    if (Array.isArray(p.refs) && p.refs.length) { meta.appendChild(h("span", { class: "muted" }, L("Rests on: ", "Se apoya en: "))); meta.appendChild(prov.chips(p.refs, 4)); }
    if (meta.childNodes.length) li.appendChild(meta);
    return li;
  }
  function pointList(pts) { var ul = h("ul", { class: "ver-pts" }); pts.forEach(function (p) { ul.appendChild(pointEl(p)); }); return ul; }

  /* ---------- one person's version ---------- */
  function personView(who) {
    var other = who === "rey" ? "gustale" : "rey";
    return {
      render: function (root) {
        var d = UC.db.extra.versions;
        var title = who === "rey" ? L("Rey's version", "Versión de Rey") : L("Gustale's version", "Versión de Gustale");
        if (!d) { root.appendChild(h("div", { class: "view-head" }, h("h2", null, title))); missing(root); return; }
        var rec = (d.records || {})[who] || {}, name = fullName(d, who);
        root.appendChild(h("div", { class: "view-head" }, h("h2", null, title),
          h("p", null, L("What " + name + " told prosecutors, topic by topic, in his own statement. It is his account only.", "Lo que " + name + " dijo a la fiscalía, tema por tema, en su propia declaración. Es solo su versión."))));

        var card = h("div", { class: "card ver-who" }, h("h3", { class: "ver-name" }, name));
        var dl = h("dl", { class: "ver-dl" });
        [[L("Role", "Cargo"), px(rec, "role")], [L("Document", "Documento"), px(rec, "doc")],
          [L("Status", "Situación"), px(rec, "status") || L("Charged; presumed innocent.", "Imputado; rige la presunción de inocencia.")]].forEach(function (r) {
          if (r[1]) { dl.appendChild(h("dt", null, r[0])); dl.appendChild(h("dd", null, r[1])); }
        });
        card.appendChild(dl);
        if (d.as_of) card.appendChild(h("p", { class: "small muted", style: "margin:0" }, L("State of play at ", "Situación al ") + day(d.as_of) + "."));
        root.appendChild(card);

        root.appendChild(h("div", { class: "disclaimer ver-notice", role: "note" },
          h("p", null, h("b", null, L("One suspect's own account, not a finding. ", "La versión de un imputado, no un hecho probado. ")),
            L("Everything below is what " + name + " said in his statement as a charged person. It has not been verified by a court or by this site, and much of it is about other people, who may dispute it. He and everyone he names are presumed innocent.",
              "Todo lo que sigue es lo que " + name + " dijo en su declaración como imputado. No ha sido verificado por un tribunal ni por este sitio, y gran parte se refiere a otras personas, que pueden discutirlo. Él y todas las personas que nombra gozan de la presunción de inocencia."))));

        var mine = topics(d).filter(function (t) { return points(t, who).length; });
        var list = h("div", { class: "ver-list" });
        mine.forEach(function (t) {
          var rel = relOf(t);
          list.appendChild(h("section", { class: "card ver-topic", id: who + "-" + slug(t.id) },
            h("div", { class: "ver-thead" }, h("h3", null, px(t, "title")),
              h("span", { class: "ver-side-links" }, relBadge(rel, true),
                h("a", { class: "ver-link", href: "#compare-" + slug(t.id), "aria-label": L("See both sides: ", "Ver ambas versiones: ") + px(t, "title") }, L("see both sides", "ver ambas versiones"), h("span", { "aria-hidden": "true" }, " →")))),
            pointList(points(t, who))));
        });
        var sec = h("section", { class: "sec" }, h("h2", null, L("Topics he addresses", "Temas que aborda")),
          h("p", { class: "muted", style: "max-width:110ch;margin:0" }, mine.length + " " + L("of", "de") + " " + topics(d).length + " " + L("topics in the comparison. Page labels refer to his statement; quotes are short extracts in the original Spanish.", "temas de la comparación. Las páginas remiten a su declaración; las citas son extractos breves en el español original.")));
        sec.appendChild(mine.length ? list : h("div", { class: "empty" }, L("No topics are recorded for this statement yet.", "Aún no hay temas registrados para esta declaración.")));
        root.appendChild(sec);
        root.appendChild(h("p", { class: "small ver-also" }, L("See also: ", "Vea también: "),
          h("a", { href: "#" + other }, other === "rey" ? L("Rey's version", "Versión de Rey") : L("Gustale's version", "Versión de Gustale")), " · ",
          h("a", { href: "#compare" }, L("Comparison of the two", "Comparación de ambas"))));
      }
    };
  }
  UC.views.rey = personView("rey");
  UC.views.gustale = personView("gustale");

  /* ---------- comparison ---------- */
  function sideEl(d, t, who) {
    var pts = points(t, who);
    var box = h("div", { class: "ver-side" }, h("h4", null, who === "rey" ? L("Rey says", "Rey dice") : L("Gustale says", "Gustale dice")));
    box.appendChild(pts.length ? pointList(pts) : h("p", { class: "ver-none" }, L("Does not address this in his statement.", "No lo aborda en su declaración.")));
    return box;
  }
  UC.views.compare = {
    render: function (root, sub, st) {
      var d = UC.db.extra.versions;
      root.appendChild(h("div", { class: "view-head" }, h("h2", null, L("Comparison", "Comparación")),
        h("p", null, L("The statements of Julio Rey and Juan Manuel Gustale to prosecutors, set side by side, topic by topic.", "Las declaraciones de Julio Rey y Juan Manuel Gustale ante la fiscalía, lado a lado, tema por tema."))));
      if (!d) { missing(root); return; }
      root.appendChild(h("div", { class: "disclaimer ver-notice", role: "note" },
        h("p", null, h("b", null, L("Two unverified statements by charged persons. ", "Dos declaraciones no verificadas de personas imputadas. ")),
          L("Neither account has been tested in court. A contradiction shows where the two accounts differ, not who is right; agreement between them does not make something a fact. Both men, and everyone they name, are presumed innocent.",
            "Ninguna de las dos versiones ha sido contrastada en juicio. Una contradicción muestra dónde difieren las versiones, no quién tiene razón; que coincidan no convierte algo en un hecho. Ambos, y todas las personas que nombran, gozan de la presunción de inocencia.")),
        d.as_of ? h("p", { class: "muted" }, L("State of play at ", "Situación al ") + day(d.as_of) + ".") : null));

      var all = topics(d), n = {};
      all.forEach(function (t) { var r = relOf(t); n[r] = (n[r] || 0) + 1; });
      var want = sub ? all.filter(function (t) { return slug(t.id) === sub; })[0] : null;
      if (!st.filter || (st.filter !== "all" && !REL[st.filter])) st.filter = "all";
      if (want && st.filter !== "all" && relOf(want) !== st.filter) st.filter = "all";   // a linked topic is never filtered away

      var sum = h("ul", { class: "ver-sum", "aria-label": L("Topics by relation", "Temas por relación") });
      sum.appendChild(h("li", null, h("b", { class: "num" }, String(all.length)), h("span", null, L("topics", "temas"))));
      RELS.forEach(function (r) { sum.appendChild(h("li", null, h("b", { class: "num" }, String(n[r] || 0)), relBadge(r))); });

      var blocks = [], count = h("p", { class: "small muted", role: "status", "aria-live": "polite", style: "margin:0" });
      var none = h("div", { class: "empty", hidden: true }, L("No topics with this relation.", "No hay temas con esta relación."));
      var pills = h("div", { class: "pills", role: "group", "aria-label": L("Filter topics by relation", "Filtrar temas por relación") });
      function apply() {
        var shown = 0;
        blocks.forEach(function (b) { var on = st.filter === "all" || b.rel === st.filter; b.el.hidden = !on; if (on) shown++; });
        Array.prototype.forEach.call(pills.children, function (b) { b.setAttribute("aria-pressed", String(b.dataset.v === st.filter)); });
        none.hidden = shown > 0;
        count.textContent = L("Showing " + shown + " of " + all.length + " topics.", "Se muestran " + shown + " de " + all.length + " temas.");
      }
      [["all", L("All", "Todos"), all.length]].concat(RELS.map(function (r) { return [r, relLabel(r), n[r] || 0]; })).forEach(function (o) {
        var b = h("button", { type: "button", class: "pill" + (o[0] === "all" ? "" : " rel-" + o[0]), data: { v: o[0] }, "aria-pressed": "false" });
        b.innerHTML = (o[0] === "all" ? "" : relGlyph(o[0])) + "<span>" + UC.esc(o[1]) + "</span><span class='n'>" + o[2] + "</span>";
        b.addEventListener("click", function () { st.filter = o[0]; UC.setSub("compare", null); apply(); });
        pills.appendChild(b);
      });
      root.appendChild(h("section", { class: "sec" }, h("h2", null, L("Where the accounts stand", "Cómo se relacionan las versiones")), sum,
        h("div", { class: "ctl" }, h("span", { class: "lab" }, L("Show", "Mostrar")), pills), count));

      var list = h("div", { class: "ver-list" });
      all.forEach(function (t) {
        var rel = relOf(t), note = px(t, "note");
        var hd = h("h3", { tabindex: "-1" }, px(t, "title"));
        var el = h("section", { class: "card ver-topic ver-cmp", id: "cmp-" + slug(t.id) },
          h("div", { class: "ver-thead" }, hd, relBadge(rel, true)),
          note ? h("p", { class: "ver-note" }, note) : null,
          h("div", { class: "ver-cols" }, sideEl(d, t, "rey"), sideEl(d, t, "gustale")));
        blocks.push({ el: el, rel: rel, hd: hd });
        list.appendChild(el);
      });
      root.appendChild(h("section", { class: "sec" }, h("h2", null, L("Topic by topic", "Tema por tema")), all.length ? list : h("div", { class: "empty" }, L("No topics are recorded yet.", "Aún no hay temas registrados.")), none));
      apply();

      if (want) {
        var tgt = blocks.filter(function (b) { return b.el.id === "cmp-" + sub; })[0];
        if (tgt) setTimeout(function () {   // after the router's own scroll-to-top
          if (!tgt.el.isConnected) return;
          tgt.el.classList.add("ver-hit");
          tgt.el.scrollIntoView({ block: "start" });
          try { tgt.hd.focus({ preventScroll: true }); } catch (e) { /* older browsers */ }
        }, 0);
      }
    }
  };
})();
