"use strict";
const byId = id => document.getElementById(id);
const book = JSON.parse(byId("lesson").textContent);
const revision = document.querySelector('meta[name="revision"]').content;
const storageKey = "plp:v1:" + book.id + ":" + revision;
const index = new Map();
const controls = new Map();
let events = [];
let saved = false;
const isDeepBook = book.schemaVersion === 2;
const claimsById = isDeepBook ? claimEntries(book) : new Map();
function sourcesOf(c) {
  if (!isDeepBook) return c.sources;
  const ids = new Set(c.blocks.flatMap(b=>b.refs || []));
  return [...ids].map(sourceFor);
}
const catalog = book.concepts.map(c => ({
  id:c.id, title:c.title, goal:c.goal, requires:c.requires || [], sources:sourcesOf(c),
  items:c.items.map(q => ({id:q.id, prompt:q.prompt, type:q.type, criterion:q.feedback}))
}));
for (const c of book.concepts) for (const q of c.items) index.set(q.id, {q,c});
function el(tag, value, cls) {
  const node = document.createElement(tag);
  if (value !== undefined) node.textContent = value;
  if (cls) node.className = cls;
  return node;
}
function button(label, action, cls) {
  const node = el("button", label, cls);
  node.type = "button";
  node.addEventListener("click", action);
  return node;
}
function status(message) { byId("status").textContent = message; }
function bundle() {
  const review = [];
  for (const c of catalog) {
    const attempts = events.filter(e=>e.concept === c.id && e.kind === "attempt");
    if (attempts.length) review.push({concept:c.id, due:reviewDate(attempts)});
  }
  return {format:"plp-evidence-v1", book:book.id, revision, catalog, events, review};
}
function grade(q, answer) {
  if (q.type === "explain") return "pending";
  const norm = s => s.trim().normalize("NFC");
  const ok = q.type === "choice" ? q.key === answer : q.accept.some(s => norm(s) === norm(answer));
  return ok ? "correct" : "incorrect";
}
function unpack(data) {
  if (!data || data.format !== "plp-evidence-v1" || data.book !== book.id || data.revision !== revision ||
      !Array.isArray(data.events)) throw Error("교재 또는 기록 버전을 확인하세요.");
  return data.events.map(e => {
    const entry = index.get(e?.item);
    if (!entry || e.concept !== entry.c.id || typeof e.id !== "string" || !e.id || e.id.length > 100 ||
        typeof e.at !== "string" || !Number.isFinite(Date.parse(e.at)) ||
        !Number.isInteger(e.hints) || e.hints < 0 || e.hints > (entry.q.hints || []).length ||
        typeof e.answer !== "string" || e.answer.length > 6000 ||
        !["hint","attempt"].includes(e.kind)) throw Error("문항 기록 형식이 맞지 않습니다.");
    if (e.kind === "attempt" && (!e.answer.trim() ||
        (entry.q.type === "choice" && !entry.q.options.includes(e.answer)))) throw Error("응답 값을 확인하세요.");
    if (e.kind === "hint" && e.hints < 1) throw Error("힌트 단계가 맞지 않습니다.");
    const expected = e.kind === "hint" ? "seen" : grade(entry.q, e.answer);
    if (e.result !== expected) throw Error("저장된 판정과 교재 기준이 일치하지 않습니다. 원래 기록을 확인하세요.");
    return {id:e.id, at:e.at, item:e.item, concept:e.concept, kind:e.kind,
      answer:e.answer, hints:e.hints, result:e.result};
  });
}
function merge(incoming) {
  const records = new Map(events.map(e => [e.id,e]));
  for (const e of incoming) if (!records.has(e.id)) records.set(e.id,e);
  events = [...records.values()].sort((a,b) => Date.parse(a.at) - Date.parse(b.at));
}
function save() {
  if (!saved) return;
  try {
    const existing = localStorage.getItem(storageKey);
    if (existing) merge(unpack(JSON.parse(existing)));
    localStorage.setItem(storageKey, JSON.stringify(bundle()));
  } catch {
    saved = false;
    byId("persist").checked = false;
    status("브라우저 저장에 실패했습니다. 현재 기록은 JSON으로 내보낼 수 있습니다.");
  }
}
function record(q,c,kind,answer,hints) {
  const result = kind === "hint" ? "seen" : grade(q,answer);
  events.push({id:crypto.randomUUID(), at:new Date().toISOString(), item:q.id, concept:c.id,
    kind, answer, hints, result});
  save();
  refresh();
}
function hintCount(item) {
  return events.reduce((n,e) => e.item === item ? Math.max(n,e.hints) : n,0);
}
function searchFrames(values, target) {
  let lo = 0, hi = values.length;
  const frames = [];
  const cells = values.map(String);
  while (lo < hi) {
    const mid = Math.floor((lo + hi) / 2);
    const smaller = values[mid] < target;
    frames.push({label:"lo="+lo+", hi="+hi, cells, active:[mid],
      observation:"mid="+mid+" · "+values[mid]+(smaller ? " < " : " ≥ ")+target+"이므로 "+
        (smaller ? "lo를 "+(mid+1) : "hi를 "+mid)+"로 옮긴다."});
    if (smaller) lo = mid+1;
    else hi = mid;
  }
  frames.push({label:"lo="+lo+", hi="+hi, cells:[...cells,"끝"], active:[lo],
    observation:"두 경계가 만났다. 삽입 위치는 "+lo+"이다."});
  return frames;
}
function labView(lab) {
  const box = el("section",undefined,"lab");
  box.append(el("h3",lab.title),el("p",lab.predict));
  const cells = el("div",undefined,"cells");
  const slider = el("input");
  let frames = lab.frames;
  if (lab.search) {
    const target = el("input");
    target.type = "number"; target.required = true; target.step = 1; target.min = -999999999; target.max = 999999999;
    target.value = lab.search.target; target.className = "target";
    const label = el("label","찾을 정수 "); label.append(target);
    frames = searchFrames(lab.search.values,lab.search.target);
    const apply = button("이 값으로 탐색",()=>{
      if (!target.reportValidity()) return;
      frames = searchFrames(lab.search.values,target.valueAsNumber);
      slider.max = frames.length-1; slider.value = 0; show();
    });
    const controls = el("div",undefined,"tools"); controls.append(label,apply); box.append(controls);
  }
  slider.type = "range"; slider.min = 0; slider.max = frames.length-1; slider.value = 0;
  slider.setAttribute("aria-label",lab.control);
  const display = el("strong");
  const observed = el("p");
  observed.setAttribute("aria-live","polite");
  function show() {
    const frame = frames[Number(slider.value)];
    cells.replaceChildren();
    for (const [i,value] of frame.cells.entries()) {
      const active = (frame.active || []).includes(i);
      const cell = el("span",value,active ? "cell on" : "cell");
      if (active) cell.setAttribute("aria-label",value+" (강조)");
      if (frame.bars) {
        const bar = el("span",undefined,"bar");
        bar.style.height = frame.bars[i]+"px";
        cell.prepend(bar);
      }
      cells.append(cell);
    }
    display.textContent = lab.control+" · "+frame.label;
    slider.setAttribute("aria-valuetext",frame.label);
    observed.textContent = frame.observation;
    prev.disabled = slider.value === slider.min;
    next.disabled = slider.value === slider.max;
  }
  const prev = button("이전",()=>{slider.stepDown(); show();});
  const next = button("다음",()=>{slider.stepUp(); show();});
  slider.addEventListener("input",show);
  const row = el("div",undefined,"row"); row.append(prev,slider,next);
  box.append(display,cells,row,observed,el("small",lab.limit)); show(); return box;
}
function itemView(q,c) {
  const form = el("fieldset");
  const legend = el("legend",q.prompt); form.append(legend);
  let read, restore;
  if (q.type === "choice") {
    const inputs = q.options.map((s,i) => {
      const radio = el("input"); radio.type = "radio"; radio.name = q.id; radio.value = s;
      const label = el("label",undefined,"choice"); label.append(radio," "+s); form.append(label);
      return radio;
    });
    read = () => inputs.find(x => x.checked)?.value || "";
    restore = a => inputs.forEach(x => {x.checked = x.value === a;});
  } else {
    const input = el(q.type === "explain" ? "textarea" : "input",undefined,"answer");
    input.setAttribute("aria-label",q.prompt); input.maxLength = 6000;
    if (q.type === "explain") input.rows = 3;
    form.append(input); read = () => input.value.trim(); restore = a => {input.value = a;};
  }
  const hints = q.hints || [];
  const hintText = el("p",undefined,"small"); hintText.setAttribute("aria-live","polite");
  const result = el("p",undefined,"response"); result.setAttribute("role","status");
  const actions = el("div",undefined,"tools");
  const hint = button("힌트",()=>record(q,c,"hint","",hintCount(q.id)+1));
  const submit = button(q.type === "explain" ? "설명 기록" : "답 확인",()=>{
    const answer = read();
    if (!answer) {result.textContent = "먼저 답을 입력하거나 선택하세요."; return;}
    record(q,c,"attempt",answer,hintCount(q.id));
  },"primary");
  actions.append(submit); if (hints.length) actions.append(hint);
  form.append(actions,hintText,result);
  controls.set(q.id, {q,hint,hintText,result,restore});
  return form;
}
function drawChapter(c) {
  const chapter = el("article",undefined,"chapter"); chapter.id = "concept-"+c.id;
  const link = el("a",c.title); link.href = "#"+chapter.id;
  const li = el("li"); li.append(link); byId("toc").append(li);
  chapter.append(el("h2",c.title),el("p",c.goal,"objective"));
  if (c.requires?.length) {
    const p = el("p","선수 개념  ","small");
    c.requires.forEach(id => {const a=el("a",book.concepts.find(v=>v.id===id).title); a.href="#concept-"+id; p.append(a," ");});
    chapter.append(p);
  }
  if (isDeepBook) {
    const subnav = el("ol");
    for (const block of c.blocks) chapter.append(renderBlock(block,c,subnav));
    if (subnav.children.length) {
      const sub = el("details");
      sub.append(el("summary","절 보기"),subnav); li.append(sub);
    }
  } else chapter.append(el("p",c.text,"copy"));
  if (c.passages?.length) {
    const texts = el("div",undefined,"passages");
    for (const passage of c.passages) {
      const tile = el("section",undefined,"passage");
      const translation = el("details");
      translation.append(el("summary","한국어 풀이"),el("p",passage.gloss));
      tile.append(el("h3",passage.title),el("blockquote",passage.quote),translation);
      const s = c.sources[passage.source];
      if (s.url) {const a = el("a",s.label,"small"); a.href=s.url; tile.append(a);}
      texts.append(tile);
    }
    chapter.append(texts);
  }
  if (c.lab) chapter.append(labView(c.lab));
  if (!isDeepBook) for (const q of c.items) chapter.append(itemView(q,c));
  if (c.cards?.length) chapter.append(el("h3","인출 카드"));
  for (const card of c.cards || []) {
    const d = el("details",undefined,"card"); d.append(el("summary",card.front),el("p",card.back)); chapter.append(d);
  }
  const source = el("details"); source.append(el("summary","출처와 자료 범위"));
  for (const s of sourcesOf(c)) {
    const p = el("p",s.kind+" · ","small");
    if (s.url) {const a = el("a",s.label); a.href = s.url; p.append(a);} else p.append(s.label);
    source.append(p);
  }
  if (!isDeepBook) chapter.append(source);
  byId("chapters").append(chapter);
}
function localDay(date) {
  const two = n => String(n).padStart(2,"0");
  return date.getFullYear()+"-"+two(date.getMonth()+1)+"-"+two(date.getDate());
}
function reviewDate(history) {
  let streak = 0, lastDay = "";
  for (const e of history) {
    const day = localDay(new Date(e.at));
    if (e.result !== "correct" || e.hints > 0) streak = 0;
    else if (day !== lastDay) streak++;
    lastDay = day;
  }
  const date = new Date(history[history.length-1].at);
  date.setDate(date.getDate()+[1,1,3,7,14,30][Math.min(5,streak)]);
  return localDay(date);
}
const resultName = {correct:"정답",incorrect:"재검토",pending:"서술형 검토 대기"};
function refresh(restore=false) {
  const attempts = events.filter(e=>e.kind === "attempt");
  const count = new Set(attempts.map(e=>e.item)).size;
  byId("progress").textContent = count+" / "+index.size+"문항 제출";
  byId("meter").max = index.size; byId("meter").value = count;
  const summary = byId("summary"); summary.replaceChildren();
  if (!count) summary.append(el("p","문제를 풀면 이곳에 시도와 복습 예정일이 표시됩니다."));
  for (const c of book.concepts) {
    const history = attempts.filter(e=>e.concept === c.id);
    if (!history.length) continue;
    const due = reviewDate(history);
    summary.append(el("h3",c.title),el("p","복습 제안 "+due+(due <= localDay(new Date()) ? " · 복습할 때입니다." : "")));
    const list = el("ul");
    for (const e of history) {
      const q = index.get(e.item).q;
      list.append(el("li",localDay(new Date(e.at))+" · "+q.prompt+" → "+e.answer+" ("+resultName[e.result]+", 힌트 "+e.hints+"개)"));
    }
    summary.append(list);
  }
  for (const [id,u] of controls) {
    const n = hintCount(id), hints = u.q.hints || [];
    u.hint.disabled = n >= hints.length;
    u.hint.textContent = n ? "다음 힌트 ("+n+"/"+hints.length+")" : "힌트";
    u.hintText.textContent = hints.slice(0,n).join(" · ");
    const last = attempts.filter(e=>e.item===id).at(-1);
    if (!last) continue;
    if (restore) u.restore(last.answer);
    const ok = last.result;
    u.result.className = ok === "incorrect" ? "response bad" : "response";
    if (ok === "correct") u.result.textContent = "정답입니다. "+u.q.feedback;
    if (ok === "incorrect") u.result.textContent = "다시 살펴보세요. "+(u.q.optionFeedback?.[last.answer] || u.q.retry || "적용한 조건과 단위를 확인해 보세요.");
    if (ok === "pending") u.result.textContent = "설명을 기록했습니다. 검토 기준 · "+u.q.feedback;
  }
}
function download(name,content,type) {
  const url = URL.createObjectURL(new Blob([content],{type}));
  const a=el("a"); a.href=url; a.download=book.id+"-"+name; document.body.append(a); a.click(); a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),2000);
}
byId("export").onclick=()=>download("evidence.json",JSON.stringify(bundle(),null,2),"application/json");
byId("import").onclick=()=>byId("file").click();
byId("file").onchange=async e=>{
  const file=e.target.files[0]; if (!file) return;
  try {
    const incoming=unpack(JSON.parse(await file.text()));
    merge(incoming); save(); refresh(true); status("같은 시도를 중복 없이 불러왔습니다.");
  } catch (err) {status("가져오기 실패 · "+err.message);}
  e.target.value="";
};
byId("notes").onclick=()=>{
  const rows=["# "+book.title, book.goal];
  for (const c of book.concepts) {
    rows.push("## "+c.title,c.goal);
    if (isDeepBook) {
      for (const b of c.blocks) {
          if (b.type === "quiz") continue;
          if (b.type === "section") {
            rows.push("### "+b.title);
            continue;
          }
          rows.push("**"+b.origin+"**",...blockText(b));
        for (const ref of b.refs || []) {
          const s = sourceFor(ref);
            rows.push(s.kind+" · "+s.label+(s.url ? " "+s.url : ""));
        }
      }
    } else rows.push(c.text);
    for (const e of events.filter(x=>x.concept===c.id && x.kind==="attempt"))
      rows.push("- "+index.get(e.item).q.prompt+" → "+e.answer+" ("+resultName[e.result]+", 힌트 "+e.hints+"개)");
    const history=events.filter(x=>x.concept===c.id && x.kind==="attempt");
    if (history.length) rows.push("복습 제안 "+reviewDate(history));
    if (!isDeepBook) for (const s of c.sources) rows.push(s.kind+" · "+s.label+(s.url ? " "+s.url : ""));
  }
  download("notes.md",rows.join("\n\n"),"text/markdown;charset=utf-8");
};
const csvCell=s=>'"'+s.replaceAll('"','""')+'"';
byId("anki").onclick=()=>{
  const rows=["#separator:Comma","#html:false","#tags column:3"];
  for (const c of book.concepts) for (const card of c.cards || [])
    rows.push([card.front,card.back,book.id+"::"+c.id].map(csvCell).join(","));
  download("anki.csv",rows.join("\r\n"),"text/csv;charset=utf-8");
};
byId("anki").hidden=!book.concepts.some(c=>c.cards?.length);
byId("theme").onclick=()=>{
  const dark=getComputedStyle(document.documentElement).colorScheme === "dark";
  document.documentElement.dataset.theme=dark ? "light" : "dark";
};
byId("print").onclick=()=>window.print();
byId("persist").onchange=e=>{
  saved=e.target.checked;
  if (saved) {status("이 브라우저에 저장합니다."); save();}
  else {
    try {localStorage.removeItem(storageKey); status("브라우저 저장본을 지웠습니다. 현재 창에서는 계속 공부할 수 있습니다.");}
    catch {status("브라우저 저장본 삭제가 차단됐습니다. 사이트 데이터 설정을 확인하세요.");}
  }
};
window.addEventListener("storage",e=>{
  if (e.key!==storageKey || !saved) return;
  if (e.newValue===null) {saved=false; byId("persist").checked=false;return;}
  try {merge(unpack(JSON.parse(e.newValue))); refresh();} catch {status("다른 창 기록을 확인할 수 없습니다.");}
});
document.title=book.title;
for (const k of ["title","goal","subject"]) byId(k).textContent=book[k];
book.concepts.forEach(drawChapter);
if (isDeepBook) {document.body.classList.add("deep-book"); showCoverage();}
try {
  const raw=localStorage.getItem(storageKey);
  if (raw) {merge(unpack(JSON.parse(raw))); saved=true; byId("persist").checked=true;}
} catch {status("이전 기록을 읽을 수 없습니다. JSON 가져오기를 사용할 수 있습니다.");}
refresh(true);
