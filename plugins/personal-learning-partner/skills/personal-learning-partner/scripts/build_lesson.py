"""Build one offline workbook from a UTF-8 lesson manifest (standard library only)."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import urlsplit

ASSETS = Path(__file__).resolve().parents[1] / "assets"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def strings(values):
    return isinstance(values, list) and all(isinstance(x, str) and x.strip() for x in values)


def fields(obj, keys, where):
    require(isinstance(obj, dict) and all(isinstance(obj.get(k), str) and obj[k].strip()
                                         for k in keys.split()), f"{where}: required {keys}")


def identifier(obj, known):
    key = obj["id"]
    require(re.fullmatch(r"[a-z][a-z0-9-]{0,63}", key) and key not in known, f"invalid or duplicate id: {key}")
    known.add(key)

def source_url(value):
    require(isinstance(value, str), "source URL must be text")
    u = urlsplit(value)
    require(u.scheme in {"https", "http"} and u.hostname and not u.username and not u.password, "source URL")


def source_map(book, ids):
    claims = set()
    sources = book.get("sourceMap", [])
    require(isinstance(sources, list), "sourceMap must be an array")
    for source in sources:
        fields(source, "id title access", "sourceMap")
        identifier(source, ids)
        require(source.get("kind", "원문") in {"원문", "외부 보충"}, "sourceMap kind")
        if "url" in source:
            source_url(source["url"])
        require(isinstance(source.get("claims"), list), "source needs claims (empty if inaccessible)")
        for claim in source["claims"]:
            fields(claim, "id claim locator", "claim")
            identifier(claim, ids)
            claims.add(claim["id"])
            if "url" in claim:
                source_url(claim["url"])
    return claims


def validate_blocks(c, ids, claims):
    from visuals_schema import validate_visual
    blocks = c.get("blocks")
    require(isinstance(blocks, list) and blocks, "ordered blocks required")
    questions = {q["id"] for q in c["items"]}
    placed = set()
    for b in blocks:
        fields(b, "type", "block")
        kind = b["type"]
        refs = b.get("refs", [])
        require(strings(refs) and set(refs) <= claims, "unresolved claim reference")
        if kind == "quiz":
            item = b.get("item")
            require(item in questions and item not in placed, "invalid or repeated quiz placement")
            placed.add(item)
            continue
        if kind == "section":
            fields(b, "id title", "section")
            identifier(b, ids)
            continue
        require(b.get("origin") in {"원문", "외부 보충", "튜터 구성", "종합 해석"}, "block origin required")
        if b["origin"] in {"원문", "외부 보충"}:
            require(refs, "source claim needed next to sourced block")
        if kind in {"explanation", "definition", "misconception"}:
            require(strings(b.get("paragraphs")) and b["paragraphs"], "paragraphs required")
        elif kind == "worked-example":
            fields(b, "title situation conclusion", kind)
            require(strings(b.get("steps")) and b["steps"], "worked example steps")
        elif kind == "comparison":
            fields(b, "title", kind)
            heads = b.get("headers")
            require(strings(heads) and len(heads) >= 2, "comparison headers")
            require(isinstance(b.get("rows"), list) and b["rows"] and
                    all(strings(row) and len(row) == len(heads) for row in b["rows"]), "comparison rows")
        elif kind == "code-example":
            fields(b, "title code", kind)
        elif kind == "visual":
            identifier(b, ids)
            validate_visual(b)
        else:
            raise ValueError(f"unknown block type: {kind}")
    require(placed == questions, "each item must appear once in its own concept")


def validate(book):
    fields(book, "id title goal subject", "book")
    identifier(book, set())
    require(isinstance(book.get("concepts"), list) and book["concepts"], "concepts required")
    version = book.get("schemaVersion", 1)
    require(type(version) is int and version in (1, 2), "unsupported schemaVersion")
    ids, previous = set(), set()
    claims = source_map(book, ids) if version == 2 else set()
    if version == 2:
        if "visualStandard" in book:
            require(book["visualStandard"] == "relational", "unknown visual standard")
        require(book.get("depth", "deep") in {"deep", "quick"}, "depth must be deep or quick")
    for c in book["concepts"]:
        fields(c, "id title goal" if version == 2 else "id title goal text", "concept")
        identifier(c, ids)
        deps = c.get("requires", [])
        require(strings(deps) and set(deps) <= previous, "order prerequisites before dependent concept")
        previous.add(c["id"])
        if version == 1:
            require(isinstance(c.get("sources"), list) and c["sources"], "source or authored example required")
        for s in c.get("sources", []):
            fields(s, "label kind", "source")
            require(s["kind"] in ("원문", "외부 보충", "튜터 구성"), "source kind")
            if "url" in s:
                source_url(s["url"])
        require(isinstance(c.get("items"), list) and c["items"], "each goal needs a task")
        for q in c["items"]:
            fields(q, "id type prompt feedback", "item")
            identifier(q, ids)
            kind = q["type"]
            require(kind in ("choice", "blank", "explain"), "item type")
            require(strings(q.get("hints", [])), "hints must be text")
            if kind == "choice":
                choices = q.get("options")
                require(strings(choices) and len(set(choices)) == len(choices) >= 2 and q.get("key") in choices, "choice key/options")
                feedback = q.get("optionFeedback", {})
                require(isinstance(feedback, dict) and set(feedback) <= set(choices) and
                        strings(list(feedback.values())), "invalid optionFeedback")
            if kind == "blank":
                require(strings(q.get("accept")) and q["accept"], "blank accepted answers")
        if version == 2:
            validate_blocks(c, ids, claims)
        for card in c.get("cards", []):
            fields(card, "front back", "card")
        for passage in c.get("passages", []):
            fields(passage, "title quote gloss", "passage")
            source = passage.get("source")
            require(type(source) is int and 0 <= source < len(c["sources"]), "passage source index")
        lab = c.get("lab")
        if lab is not None:
            fields(lab, "title predict control limit", "lab")
            if "search" in lab:
                model = lab["search"]
                values = model["values"]
                require(isinstance(values, list) and 1 <= len(values) <= 64 and
                        all(type(v) is int and abs(v) < 10**9 for v in values) and values == sorted(values),
                        "search values must be ordered integers")
                require(type(model.get("target")) is int and abs(model["target"]) < 10**9, "search target")
                continue
            require(isinstance(lab.get("frames"), list) and len(lab["frames"]) >= 2, "at least two frames")
            for frame in lab["frames"]:
                fields(frame, "label observation", "frame")
                require(strings(frame.get("cells")) and frame["cells"], "frame cells")
                require(all(type(i) is int and 0 <= i < len(frame["cells"]) for i in frame.get("active", [])), "frame selection")
                if "bars" in frame:
                    bars = frame["bars"]
                    require(len(bars) == len(frame["cells"]) and all(type(x) in (int, float) and 0 <= x <= 100 for x in bars), "normalized bars")


def build(manifest, output):
    require(output.suffix.lower() == ".html", "output must end in .html")
    book = json.loads(manifest.read_text(encoding="utf-8-sig"))
    validate(book)
    if book.get("schemaVersion") == 2 and book.get("depth", "deep") == "deep":
        from lesson_quality import preflight
        issues = preflight(book)
        require(not issues, "심층 교재 집필 점검: " + " / ".join(issues))
    data = json.dumps(book, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    revision = hashlib.sha256(data.encode()).hexdigest()[:16]
    template = (ASSETS / "book.html").read_text(encoding="utf-8")
    parts = {"STYLE": "book.css", "RUNTIME": "book.js"}
    uses_graphics = any(b.get("type") == "visual" and b.get("kind") == "graphic"
                        for c in book["concepts"] for b in c.get("blocks", []))
    for token, filename in parts.items():
        files = [filename]
        if book.get("schemaVersion") == 2:
            files = ["blocks.css", "visuals.css"] if token == "STYLE" else ["visuals.js", "blocks.js"]
            if uses_graphics:
                files.append("graphics.css" if token == "STYLE" else "graphics.js")
            files = [filename, *files] if token == "STYLE" else [*files, filename]
        template = template.replace("<!--" + token + "-->", "\n".join((ASSETS / f).read_text(encoding="utf-8") for f in files))
    # Escape the raw-text element terminator even in a quoted learner-provided title.
    page = template.replace("__REVISION__", revision).replace("<!--LESSON-->", data.replace("<", "\\u003c"))
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as f:
        temporary = Path(f.name)
    try:
        temporary.write_text(page, encoding="utf-8")
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("manifest", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    try:
        build(args.manifest, args.output)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        cli.exit(2, f"교재 생성 실패: {exc}\n")
