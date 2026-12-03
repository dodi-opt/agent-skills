"use strict";
// Book data is always rendered as text. Only validated source URLs become links.
function claimEntries(book) {
  const entries = new Map();
  for (const source of book.sourceMap || []) {
    for (const claim of source.claims) entries.set(claim.id, {source, claim});
  }
  return entries;
}
function sourceFor(ref) {
  const {source,claim} = claimsById.get(ref);
  return {kind:source.kind || "원문", label:source.title+" · "+claim.locator, url:claim.url || source.url};
}
function citation(b) {
  const line = el("div",undefined,"citation");
  line.append(el("span",b.origin));
  for (const ref of b.refs || []) {
    const s = sourceFor(ref);
    const link = el(s.url ? "a" : "span",s.label);
    if (s.url) link.href = s.url;
    line.append(link);
  }
  return line;
}
function blockText(b) {
  switch (b.type) {
    case "worked-example": return [b.title,b.situation,...b.steps,b.conclusion];
    case "comparison": return [b.title,b.headers.join(" / "),...b.rows.map(r=>r.join(" / "))];
    case "code-example": return [b.title,b.code];
    case "visual": return [b.title,b.intro,b.reading].filter(Boolean);
    case "quiz": return [];
    default: return [b.title,...(b.paragraphs || [])].filter(Boolean);
  }
}
function renderBlock(b,c,subnav) {
  if (b.type === "quiz") return itemView(c.items.find(q=>q.id===b.item),c);
  if (b.type === "section") {
    const heading = el("h3",b.title,"section-title");
    heading.id = "section-"+b.id;
    const link = el("a",b.title);
    link.href = "#"+heading.id;
    const li = el("li"); li.append(link); subnav.append(li);
    return heading;
  }
  const wrap = el("div",undefined,"reading-block "+b.type);
  if (b.type === "visual") {
    wrap.id = "figure-" + b.id;
    wrap.append(visualView(b));
  } else {
    if (b.title) wrap.append(el("h4",b.title));
    if (b.type === "worked-example") {
      wrap.append(el("p",b.situation));
      const list = el("ol");
      b.steps.forEach(s=>list.append(el("li",s)));
      wrap.append(list,el("p",b.conclusion,"inference"));
    } else if (b.type === "comparison") {
      const region = el("div",undefined,"comparison-scroll");
      const table = el("table");
      table.setAttribute("aria-label",b.title);
      const row = table.createTHead().insertRow();
      for (const label of b.headers) {const th = el("th",label); th.scope="col"; row.append(th);}
      const body = table.createTBody();
      for (const values of b.rows) {
        const row = body.insertRow();
        values.forEach((value,i)=>{
          const cell=el(i ? "td":"th",value);
          if (!i) cell.scope="row";
          row.append(cell);
        });
      }
      region.tabIndex=0; region.setAttribute("role","region"); region.setAttribute("aria-label",b.title);
      region.append(table); wrap.append(region);
    } else if (b.type === "code-example") {
      const pre = el("pre"); pre.append(el("code",b.code)); wrap.append(pre);
    } else {
      b.paragraphs.forEach(p=>wrap.append(el("p",p)));
    }
  }
  wrap.append(citation(b));
  return wrap;
}
function showCoverage() {
  if (!book.sourceMap?.length) return;
  const panel = el("details",undefined,"coverage");
  panel.append(el("summary","원본 자료와 교재에서 다룬 주장"));
  for (const source of book.sourceMap) {
    const group=el("section"); group.append(el("h3",source.title),el("p",source.access,"small"));
    const list=el("ul");
    for (const claim of source.claims) {
      const li=el("li",claim.claim+" ");
      const url=claim.url || source.url;
      if (url) {const a=el("a",claim.locator); a.href=url; li.append(a);}
      for (const c of book.concepts.filter(c=>c.blocks.some(b=>b.refs?.includes(claim.id)))) {
        const a=el("a","↳ "+c.title,"coverage-target"); a.href="#concept-"+c.id; li.append(" ",a);
      }
      list.append(li);
    }
    group.append(list); panel.append(group);
  }
  document.querySelector(".intro").after(panel);
}
