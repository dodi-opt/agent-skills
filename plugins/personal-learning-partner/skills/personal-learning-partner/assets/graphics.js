/* Trusted offline views. Manuscripts supply labels, relationships and bounded numbers. */
const graphicsView = (() => {
  const ns = "http://www.w3.org/2000/svg";
  let serial = 0;
  function element(tag, cls, value) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (value !== undefined) node.textContent = value;
    return node;
  }
  function svg(tag, attributes = {}, value) {
    const node = document.createElementNS(ns, tag);
    for (const [k, v] of Object.entries(attributes)) node.setAttribute(k, v);
    if (value !== undefined) node.textContent = value;
    return node;
  }
  function button(label, action) {
    const b = element("button", "", label);
    b.type = "button";
    b.addEventListener("click", action);
    return b;
  }
  function live() {
    const p = element("p", "g21-reading");
    p.setAttribute("aria-live", "polite");
    p.setAttribute("aria-atomic", "true");
    return p;
  }
  function canvas(width, height, title, description, interactive = false) {
    const prefix = "g21-" + (++serial);
    const root = svg("svg", {viewBox: "0 0 " + width + " " + height,
      class: "g21-canvas", role: interactive ? "group" : "img",
      "aria-labelledby": prefix + "-title", "aria-describedby": prefix + "-desc"});
    root.append(svg("title", {id: prefix + "-title"}, title), svg("desc", {id: prefix + "-desc"}, description));
    const defs = svg("defs");
    for (const tone of ["flow", "feedback", "active", "future"]) {
      const marker = svg("marker", {id: prefix + "-" + tone, viewBox: "0 0 10 10",
        refX: 9, refY: 5, markerWidth: 9, markerHeight: 9, orient: "auto", markerUnits: "userSpaceOnUse"});
      marker.append(svg("path", {d: "M0 0 L10 5 L0 10 L2.3 5 Z", class: "g21-tip-" + tone}));
      defs.append(marker);
    }
    root.append(defs);
    function arrow(points, tone = "flow", style = "flow") {
      const line = svg("polyline", {points: points.map(p => p.join(",")).join(" "), class: "g21-edge g21-" + style});
      paint(line, tone);
      return line;
    }
    function paint(line, tone) {
      line.dataset.tone = tone;
      line.setAttribute("marker-end", "url(#" + prefix + "-" + tone + ")");
    }
    return {root, arrow, paint};
  }
  function label(x, y, value, cls = "", anchor = "middle") {
    return svg("text", {x, y, class: "g21-text " + cls, "text-anchor": anchor}, value);
  }
  function actionNode(node, name, action) {
    node.setAttribute("role", "button");
    node.setAttribute("aria-label", name);
    node.setAttribute("tabindex", "0");
    node.addEventListener("click", action);
    node.addEventListener("keydown", event => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        action();
      }
    });
  }
  function plotNetwork(diagram, title, description) {
    const {width, height, edges, nodes} = diagram;
    const map = new Map(nodes.map(n => [n.id, n]));
    const graph = canvas(width, height, title, description + " " +
      edges.map(e => map.get(e.from).label + " → " + map.get(e.to).label + (e.caption ? " (" + e.caption.text + ")" : "")).join(". "));
    const wires = svg("g"), annotations = svg("g"), vertices = svg("g");
    const views = new Map(), boxes = new Map();
    graph.root.append(wires, annotations, vertices);
    function port(n, side) {
      const h = n.note ? 24 : 16;
      return ({n: [n.x, n.y-h], s: [n.x, n.y+h], w: [n.x-n.w/2, n.y], e: [n.x+n.w/2, n.y]})[side];
    }
    for (const edge of edges) {
      const points = [port(map.get(edge.from), edge.ports[0]), ...edge.via, port(map.get(edge.to), edge.ports[1])];
      const line = graph.arrow(points, edge.style === "feedback" ? "feedback" : "flow", edge.style);
      line.dataset.edge = edge.id;
      wires.append(line);
      if (edge.caption) annotations.append(label(edge.caption.x, edge.caption.y, edge.caption.text, "g21-wire-label"));
      views.set(edge.id, line);
    }
    for (const n of nodes) {
      const h = n.note ? 48 : 32;
      const group = svg("g", {class: "g21-node", "data-role": n.role, "data-node": n.id});
      group.append(svg("rect", {x: n.x-n.w/2, y: n.y-h/2, width: n.w, height: h, rx: n.role === "input" ? h/2 : 6}),
        label(n.x, n.y + (n.note ? -2 : 5), n.label, "g21-node-label"));
      if (n.note) group.append(label(n.x, n.y+15, n.note, "g21-node-note"));
      if (n.role === "output") group.append(svg("line", {x1:n.x-n.w/2+8, x2:n.x-n.w/2+8, y1:n.y-h/2+5, y2:n.y+h/2-5, class:"g21-output-rule"}));
      vertices.append(group);
      boxes.set(n.id, group);
    }
    function highlight(ids) {
      const selected = new Set(ids), endpoints = new Set();
      for (const e of edges) {
        const active = selected.has(e.id), line = views.get(e.id);
        if (active) { endpoints.add(e.from); endpoints.add(e.to); wires.append(line); }
        graph.paint(line, active ? "active" : e.style === "feedback" ? "feedback" : "flow");
      }
      for (const [id, group] of boxes) group.classList.toggle("g21-chosen", endpoints.has(id));
    }
    return {root: graph.root, highlight};
  }
  function chooser(entries, action) {
    const nav = element("div", "g21-choices");
    const buttons = entries.map((name, i) => button(name, () => select(i)));
    function select(i) {
      buttons.forEach((b,j) => b.setAttribute("aria-pressed", String(i === j)));
      action(i);
    }
    nav.append(...buttons);
    select(0);
    return nav;
  }
  function network(block, body) {
    const plot = plotNetwork(block.diagram, block.title, block.intro);
    const note = live(), paths = block.paths;
    const styles = new Set(block.diagram.edges.map(e=>e.style));
    const descriptions = ["화살촉은 출발점에서 도착점으로 향한다."];
    if (styles.has("feedback")) descriptions.push("긴 점선은 되돌아가는 연결이다.");
    if (styles.has("shortcut")) descriptions.push("짧은 점선은 중간 지점을 건너뛰는 연결이다.");
    const legend = block.legend || descriptions.join(" ");
    if (!paths.length) {
      body.append(plot.root, element("p","g21-key",legend));
      return;
    }
    const options = chooser(["전체 연결", ...paths.map(p => p.label)], i => {
      plot.highlight(i ? paths[i-1].edges : []);
      note.textContent = i ? paths[i-1].detail : legend;
    });
    body.append(options, plot.root, note);
    printList(body, paths.map(p => [p.label, p.detail]));
  }
  function atlas(block, body) {
    const grid = element("div", "g21-atlas-grid");
    for (const p of block.panels) {
      const panel = element("section", "g21-small-multiple");
      panel.append(element("h4", "", p.title), element("p", "g21-original", p.subtitle),
        plotNetwork(p.diagram, p.title, p.detail).root, element("p", "g21-atlas-detail", p.detail));
      grid.append(panel);
    }
    body.append(grid);
  }
  function printList(body, rows) {
    const dl = element("dl", "g21-print");
    for (const [name, detail, illustration] of rows) {
      const dd=element("dd","",detail);
      if (illustration) dd.append(illustration);
      dl.append(element("dt","",name),dd);
    }
    body.append(dl);
  }
  function lifeline(block, body) {
    const actors = block.actors, events = block.events;
    const width = Math.max(360, actors.length * 118), height = 66 + events.length*54 + events.filter(f => f.handoff).length*28;
    const chart = canvas(width, height, block.title, actors.map(a => a.label).join(" · ") + ". " +
      events.map((f,i) => (i+1) + ". " + f.title + " " + f.detail).join(" "));
    const actorViews = new Map(), positions = new Map(), messages = [];
    actors.forEach((a,i) => {
      const x = 48 + (width-105)*i/(actors.length-1);
      positions.set(a.id,x);
      chart.root.append(svg("line", {x1:x,y1:42,x2:x,y2:height-10,class:"g21-life"}));
      const group = svg("g", {class:"g21-actor", "data-actor":a.id});
      group.append(svg("rect",{x:x-43,y:8,width:86,height:33,rx:6}),label(x,30,a.label,"g21-node-label"));
      actorViews.set(a.id,group);
      chart.root.append(group);
    });
    let y = 77;
    function signal(f, row, group) {
      const a = positions.get(f.from), b = positions.get(f.to), self = a === b;
      const points = self ? [[a,row-3],[a+30,row-3],[a+30,row+10],[a,row+10]] : [[a,row],[b,row]];
      const line = chart.arrow(points);
      group.append(line, label(self ? a-7 : (a+b)/2, row-7, f.label, "g21-signal-label", self ? "end" : "middle"));
      return line;
    }
    events.forEach((f,i) => {
      const group = svg("g", {class:"g21-message","data-step":i+1});
      const stripe = svg("rect", {x:0,y:y-23,width,height:f.handoff?75:47,rx:6,class:"g21-stripe"});
      group.append(stripe, label(10,y+3,String(i+1),"g21-step-index"));
      const lines = [];
      if (f.handoff) {lines.push(signal(f.handoff, y, group)); y+=28;}
      lines.push(signal(f,y,group));
      if (f.status) {
        const mark=svg("g",{class:"g21-result","data-result":f.status,transform:"translate(28 "+y+")"});
        if (f.status==="pass") {
          mark.append(svg("circle",{cx:0,cy:0,r:8}),svg("path",{d:"M-4 0 L-1 3 L4 -3"}));
        } else {
          mark.append(svg("polygon",{points:"0,-9 9,0 0,9 -9,0"}),svg("path",{d:"M0 -4 L0 1 M0 3 L0 4"}));
        }
        group.append(mark);
      }
      messages.push({group, lines});
      chart.root.append(group);
      y+=54;
    });
    const controls = element("div","g21-sequence-nav"), rangeLabel = element("label","g21-range");
    const counter = element("strong"), range = element("input");
    range.type="range"; range.min="1"; range.max=String(events.length);
    range.setAttribute("aria-label","시퀀스 단계");
    rangeLabel.append(counter, range);
    let current = 0;
    const prev = button("이전 단계",() => show(current-1)), next = button("다음 단계",() => show(current+1));
    range.addEventListener("input", () => show(Number(range.value)-1));
    const note = live();
    function show(i) {
      current=i;
      const f=events[i], people=new Set([f.from,f.to,f.handoff?.from,f.handoff?.to]);
      counter.textContent = (i+1)+" / "+events.length+" · "+f.title;
      range.value=String(i+1); range.setAttribute("aria-valuetext",counter.textContent);
      prev.disabled=i===0; next.disabled=i===events.length-1;
      for (const [id,view] of actorViews) view.classList.toggle("g21-chosen",people.has(id));
      messages.forEach(({group, lines},j) => {
        group.dataset.state = j===i ? "current" : j<i ? "done" : "future";
        lines.forEach(l => chart.paint(l,j===i ? "active" : j<i ? "flow" : "future"));
      });
      note.textContent = f.detail;
    }
    controls.append(rangeLabel,prev,next);
    const hasResults=events.some(f=>f.status);
    const resultKey=hasResults?"　◇ ! · 실패 증거　○ ✓ · 통과 증거":"";
    body.append(controls,note,chart.root,
      element("p","g21-key g21-interactive-only","굵은 선 · 현재 단계　실선 · 지난 전달　점선 · 예정된 전달"+resultKey),
      element("p","g21-key g21-print","위에서 아래로 시간순이다. 세로 점선은 참여자의 생명선, 가로 화살표는 전달, 같은 생명선으로 돌아오는 화살표는 그 참여자의 동작이다."+resultKey));
    printList(body,events.map((f,i) => [(i+1)+". "+f.title,f.detail]));
    show(0);
  }
  function tree(block, body) {
    const nodes = new Map(block.nodes.map(n => [n.id,n])), rows = [], byId = new Map();
    function visit(id, depth, parent, condition) {
      const node = nodes.get(id);
      const row = {node, parent, condition, x:10+depth*23, y:9+rows.length*55};
      rows.push(row); byId.set(id,row);
      for (const choice of node.choices || []) visit(choice.to,depth+1,id,choice.label);
    }
    visit(block.start,0,null,"");
    const width = Math.max(360, ...rows.map(r => r.x+268));
    const chart = canvas(width,rows.length*55+8,block.title,block.intro,true);
    const wires = svg("g"), cards = svg("g");
    chart.root.append(wires,cards);
    const note = live(), marks = new Map();
    function select(id) {
      const path = new Set(), names = [];
      let current = byId.get(id);
      while (current) {
        path.add(current.node.id);
        if (current.condition) names.unshift(current.condition);
        current = byId.get(current.parent);
      }
      for (const [key, {group,line}] of marks) {
        group.classList.toggle("g21-chosen",path.has(key));
        group.setAttribute("aria-pressed",String(key===id));
        if (line) {
          chart.paint(line,path.has(key)?"active":"flow");
          if (path.has(key)) wires.append(line);
        }
      }
      const n = nodes.get(id);
      note.textContent = (names.length ? names.join(" → ") + " → " : "") + n.label + " " +
        (n.detail || "아래에서 이 질문에 해당하는 조건을 선택한다.");
    }
    for (const {node,parent,condition,x,y} of rows) {
      let line;
      if (parent) {
        const p = byId.get(parent), stem = p.x+8;
        line = chart.arrow([[stem,p.y+43],[stem,y+21],[x-2,y+21]]);
        line.dataset.to = node.id;
        wires.append(line);
      }
      const group = svg("g",{class:"g21-branch","data-node":node.id,"data-leaf":!node.choices});
      group.append(svg("rect",{x,y,width:width-x-9,height:43,rx:6}));
      if (condition) group.append(label(x+10,y+15,condition,"g21-condition","start"));
      group.append(label(x+10,y+(condition?34:27),node.label,"g21-node-label","start"));
      actionNode(group,(condition?condition+" · ":"")+node.label,()=>select(node.id));
      cards.append(group);
      marks.set(node.id,{group,line});
    }
    select(block.start);
    body.append(chart.root,note);
    printList(body, rows.filter(r=>r.node.detail).map(r=>[r.node.label,r.node.detail]));
  }
  const coverage = {
    guide:["◇","안내"], prevent:["◆","예방"], detect:["◎","탐지"],
    enforce:["▣","집행"], judge:["△","판단"], none:["—",""]
  };
  function gateDiagram(title, steps) {
    const gate=canvas(350,72,title,steps.join(" → "));
    gate.root.append(label(175,15,title,"g21-condition"));
    const starts=[2,127,249], widths=[95,92,99];
    steps.forEach((name,i)=>{
      if (i) gate.root.append(gate.arrow([[starts[i-1]+widths[i-1],45],[starts[i]-1,45]]));
      const group=svg("g",{class:"g21-node","data-role":i===2?"output":"check"});
      group.append(svg("rect",{x:starts[i],y:28,width:widths[i],height:34,rx:5}),
        label(starts[i]+widths[i]/2,50,name,"g21-node-label"));
      gate.root.append(group);
    });
    return gate.root;
  }
  function safeguards(block,body) {
    body.append(element("p","g21-source-note",block.sourceNote));
    const width = 100+block.risks.length*79, height=48+block.controls.length*43;
    const chart = canvas(width,height,block.title,block.sourceNote,true);
    const cols = [], note = live(), headers = [];
    const selectedGate=element("div","g21-interactive-only");
    function select(i) {
      cols.forEach((c,j) => c.classList.toggle("g21-chosen",i===j));
      headers.forEach((h,j) => h.setAttribute("aria-pressed",String(i===j)));
      const risk=block.risks[i];
      note.textContent = risk.detail;
      selectedGate.replaceChildren(...(risk.gate?[gateDiagram(risk.label+"의 경로",risk.gate)]:[]));
    }
    block.risks.forEach((r,i) => {
      const x=100+i*79;
      const col=svg("g",{class:"g21-column","data-risk":i});
      col.append(svg("rect",{x,y:4,width:73,height:height-8,rx:7,class:"g21-column-fill"}),
        svg("line",{x1:x+36,y1:38,x2:x+36,y2:height-18,class:"g21-column-line"}));
      const head=svg("g",{class:"g21-risk"});
      head.append(svg("rect",{x:x+1,y:6,width:71,height:33,rx:5}),label(x+36,28,r.label,"g21-col-name"));
      actionNode(head,r.label+" 경로 강조",()=>select(i));
      col.append(head); headers.push(head); cols.push(col);
      chart.root.append(col);
    });
    block.controls.forEach((c,j) => {
      const y=68+j*43;
      chart.root.append(label(90,y+4,c.label,"g21-row-name","end"));
      c.cells.forEach((cell,i) => {
        const x=136+i*79, [symbol,verb]=coverage[cell];
        const group=svg("g",{class:"g21-cell","data-cell":cell});
        group.append(svg("rect",{x:x-30,y:y-13,width:60,height:26,rx:11}),
          label(x,y+5,symbol+(verb?" "+verb:""),"g21-matrix-label"));
        cols[i].append(group);
      });
    });
    select(0);
    const key=element("p","g21-key","— 표시는 이 장치가 해당 실패를 직접 판별하지 않는다는 뜻이다.");
    key.append(element("span","g21-interactive-only"," 열 제목을 선택해 그 경로의 사례를 읽는다."));
    body.append(chart.root,key,note,selectedGate);
    printList(body,block.risks.map(r=>[r.label,r.detail,r.gate?gateDiagram(r.label+"의 경로",r.gate):null]));
    if (block.gate && block.risks.some(r=>!r.gate)) body.append(gateDiagram("별도로 제시된 경로 예시",block.gate));
    const scopes=element("dl","g21-scope");
    for (const c of block.controls) {
      const dd=element("dd");
      dd.append(element("p","",c.scope),element("p","g21-limit","한계 · "+c.limit));
      scopes.append(element("dt","",c.label),dd);
    }
    body.append(scopes);
  }
  const renderers = new Map(Object.entries({network, atlas, lifeline, tree, safeguards}));
  return function graphicsView(block) {
    const render=renderers.get(block.model);
    if (!render) throw new Error("Unsupported graphic model");
    const figure=element("figure","g21 g21-"+block.model);
    figure.dataset.visualId=block.id;
    const caption=element("figcaption","g21-caption");
    caption.append(element("h3","",block.title),element("p","",block.intro));
    figure.append(caption);
    render(block,figure);
    for (const drawing of figure.querySelectorAll("svg.g21-canvas")) {
      const w = drawing.viewBox.baseVal.width;
      if (w <= 480) continue;
      const viewport = element("div","g21-pan");
      viewport.setAttribute("role","region");
      viewport.setAttribute("aria-label",block.title+" · 가로로 이동해 전체 보기");
      viewport.tabIndex=0;
      drawing.replaceWith(viewport);
      drawing.style.setProperty("--g21-natural-width", w+"px");
      viewport.append(drawing);
    }
    return figure;
  };
})();
