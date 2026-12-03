/* Offline teaching figures. Book content is inserted only as text. */
function visualView(block) {
  if (block.kind === "graphic") return graphicsView(block);
  const make = (tag, cls, value) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (value !== undefined) node.textContent = value;
    return node;
  };
  const control = (label, action, cls) => {
    const node = make("button", cls, label);
    node.type = "button";
    node.addEventListener("click", action);
    return node;
  };
  const figure = make("figure", "plv plv-" + block.kind);
  const caption = make("figcaption", "plv-caption");
  caption.append(make("h3", "", block.title), make("p", "", block.intro));
  figure.append(caption);

  function printedList(entries) {
    const list = make("ol", "plv-print");
    for (const [title, body] of entries) {
      const li = make("li");
      li.append(make("strong", "", title), make("p", "", body));
      list.append(li);
    }
    figure.append(list);
  }
  function selection(buttons, i) {
    buttons.forEach((btn, j) => btn.setAttribute("aria-pressed", String(i === j)));
  }
  function panel() {
    const body = make("div", "plv-panel");
    body.setAttribute("aria-live", "polite");
    body.setAttribute("aria-atomic", "true");
    return body;
  }
  function map() {
    const rail = make("ol", "plv-map-rail");
    const body = panel();
    const buttons = [];
    const show = i => {
      const n = block.nodes[i];
      selection(buttons, i);
      body.replaceChildren(make("strong", "", n.label), make("p", "", n.detail));
    };
    block.nodes.forEach((n, i) => {
      const li = make("li");
      const btn = control("", () => show(i), "plv-map-node");
      btn.append(make("span", "plv-node-label", n.label), make("span", "plv-node-summary", n.summary));
      buttons.push(btn);
      li.append(btn);
      if (i < block.nodes.length - 1) li.append(make("span", "plv-edge", n.link));
      rail.append(li);
    });
    const feedback = make("p", "plv-feedback");
    const loop = make("span", "plv-loop", "↺");
    loop.setAttribute("aria-hidden", "true");
    feedback.append(loop, make("span", "", block.feedback));
    figure.append(rail, body, feedback);
    printedList(block.nodes.map(n => [n.label + " · " + n.summary, n.detail]));
    show(0);
  }
  function decision() {
    const nodes = new Map(block.nodes.map(n => [n.id, n]));
    const path = [{id:block.start}];
    const step = make("div", "plv-decision-step");
    function render(focus) {
      const n = nodes.get(path[path.length - 1].id);
      step.replaceChildren();
      if (path.length > 1) {
        const trail = make("ol", "plv-trail");
        trail.setAttribute("aria-label", "선택한 조건");
        path.slice(1).forEach(hop => trail.append(make("li", "", hop.label)));
        step.append(trail);
      }
      const head = make("h4", "plv-decision-head", n.question || n.label);
      head.tabIndex = -1;
      step.append(head);
      if (n.choices) {
        const options = make("div", "plv-branches");
        n.choices.forEach(c => options.append(control(c.label, () => {
          path.push({id:c.to, label:c.label});
          render(true);
        }, "plv-branch")));
        step.append(options);
      } else {
        step.append(make("p", "plv-outcome", n.detail));
      }
      if (path.length > 1) {
        step.append(control("이전 갈림길", () => {
          path.pop();
          render(true);
        }, "plv-back"));
      }
      if (focus) head.focus();
    }
    figure.append(step);
    render(false);
    const paths = [];
    function walk(id, trail) {
      const n = nodes.get(id);
      if (n.choices) n.choices.forEach(c => walk(c.to, [...trail, c.label]));
      else paths.push([trail.join(" → ") + " → " + n.label, n.detail]);
    }
    walk(block.start, []);
    printedList(paths);
  }
  function sequence() {
    let current = 0;
    const rail = make("ol", "plv-steps");
    const body = panel();
    const nav = make("div", "plv-nav");
    const prev = control("이전 단계", () => show(current - 1));
    const next = control("다음 단계", () => show(current + 1));
    const buttons = block.frames.map((f, i) => {
      const li = make("li");
      const btn = control("", () => show(i), "plv-stop");
      const marker = make("span", "plv-step-number", String(i + 1));
      btn.append(marker, make("span", "", f.label));
      li.append(btn);
      rail.append(li);
      return btn;
    });
    function show(i) {
      current = i;
      const f = block.frames[i];
      selection(buttons, i);
      const obs = make("p", "plv-observation");
      obs.append(make("strong", "", "관찰 기록"), make("span", "", f.evidence));
      body.replaceChildren(make("strong", "", f.actor), make("p", "", f.action), obs);
      prev.disabled = i === 0;
      next.disabled = i === block.frames.length - 1;
    }
    nav.append(prev, next);
    figure.append(rail, body, nav);
    printedList(block.frames.map(f => [f.label + " · " + f.actor, f.action + " " + f.evidence]));
    show(0);
  }
  function coordination() {
    const opts = make("div", "plv-inputs");
    const result = make("div", "plv-comparison");
    const value = make("p", "plv-conclusion");
    value.setAttribute("aria-live", "polite");
    const fields = [];
    function slider(label, initial, min, max) {
      const wrap = make("label", "plv-range");
      const row = make("span", "plv-var");
      const count = make("span");
      count.setAttribute("aria-hidden", "true");
      row.append(make("span", "", label), count);
      const input = make("input");
      input.type = "range";
      input.min = String(min);
      input.max = String(max);
      input.value = String(initial);
      input.addEventListener("input", draw);
      wrap.append(row, input);
      opts.append(wrap);
      fields.push({input, count});
    }
    block.tasks.forEach(t => slider(t.label, t.minutes, 1, block.maxTask));
    slider("조정 시간", block.overhead, 0, block.maxOverhead);
    const [first, second] = block.tasks.map(t => t.label);
    const dependence = make("label", "plv-dependency");
    const linked = make("input");
    linked.type = "checkbox";
    linked.addEventListener("change", draw);
    dependence.append(linked, make("span", "", second + "를 시작하려면 " + first + "의 결과가 필요하다"));
    function draw() {
      const [a, b, cost] = fields.map(({input, count}) => {
        count.textContent = input.value + "분";
        input.setAttribute("aria-valuetext", input.value + "분");
        return Number(input.value);
      });
      const serial = a + b;
      const work = linked.checked ? serial : Math.max(a, b);
      const team = work + cost;
      const scale = Math.max(serial, team);
      function schedule(label, total, entries) {
        const group = make("div", "plv-schedule");
        const header = make("div", "plv-schedule-title");
        header.append(make("strong", "", label), make("b", "", total + "분"));
        group.append(header);
        for (const [name, start, length, style] of entries) {
          const lane = make("div", "plv-lane");
          const text = make("span", "", name);
          const track = make("div", "plv-track");
          const bar = make("span", "plv-bar plv-bar-" + style);
          bar.style.marginInlineStart = (start / scale * 100) + "%";
          bar.style.width = (length / scale * 100) + "%";
          bar.hidden = length === 0;
          track.setAttribute("aria-hidden", "true");
          track.append(bar);
          lane.append(text, track, make("span", "plv-interval", length ? start + "–" + (start + length) + "분" : "0분"));
          group.append(lane);
        }
        return group;
      }
      const solo = schedule("한 사람 · 순차", serial, [[first, 0, a, "a"], [second, a, b, "b"]]);
      const teamSchedule = schedule("두 사람 · " + (linked.checked ? "선행 작업 대기" : "동시 시작"), team,
        [[first, 0, a, "a"], [second, linked.checked ? a : 0, b, "b"], ["조정", work, cost, "cost"]]);
      result.replaceChildren(solo, teamSchedule);
      const delta = serial - team;
      const verdict = delta === 0 ? "두 일정의 소요 시간이 같다." :
        (delta > 0 ? "두 사람에게 맡기면 " : "한 사람이 맡으면 ") + Math.abs(delta) + "분 빠르다.";
      const timing = linked.checked ? "두 사람에게 맡겨도 앞 작업이 끝나야 다음 작업을 시작한다." :
        "동시에 시작하면 더 오래 걸리는 작업이 끝난 뒤 조정한다.";
      value.textContent = verdict + " " + timing + " 두 사람의 일정은 작업 " + work + "분과 조정 " + cost + "분을 합쳐 " + team + "분이다.";
    }
    opts.append(dependence);
    figure.append(make("p", "plv-assumption", block.assumptions), opts, result, value, make("p", "plv-limit", block.limit));
    draw();
  }
  ({map, decision, sequence, coordination})[block.kind]();
  return figure;
}
