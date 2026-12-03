"""Inspect a V2 draft. Structural evidence supports, but cannot replace, editorial review."""
import argparse
import json
from pathlib import Path


def inspect(book):
    coverage = {claim["id"]: [] for source in book.get("sourceMap", []) for claim in source["claims"]}
    chapters = []
    for c in book["concepts"]:
        blocks = c.get("blocks", [])
        for ref in dict.fromkeys(ref for b in blocks for ref in b.get("refs", [])):
            coverage[ref].append(c["id"])
        chapters.append({"id": c["id"], "goal": c["goal"], "kinds": [b["type"] for b in blocks],
                         "tasks": [q["prompt"] for q in c["items"]]})
    visuals = {b["id"]: {"chapter": c["id"], "kind": b.get("model", b["kind"]),
                         "observe": b["intro"]}
               for c in book["concepts"] for b in c.get("blocks", []) if b["type"] == "visual"}
    return {"coverage": coverage, "chapters": chapters, "figures": visuals}


def preflight(book):
    report = inspect(book)
    issues = []
    kinds = {k for c in report["chapters"] for k in c["kinds"]}
    for ref, uses in report["coverage"].items():
        if not uses:
            issues.append(f"원고에서 설명되지 않은 주장 {ref}")
    for c in report["chapters"]:
        if not {"explanation", "definition"} & set(c["kinds"]):
            issues.append(f"{c['id']}의 개념 설명이 비어 있음")
    for c in book["concepts"]:
        prose = [p for b in c["blocks"] if b["type"] in {"explanation", "definition", "misconception"}
                 for p in b["paragraphs"]]
        application = [b for b in c["blocks"] if b["type"] in
                       {"worked-example", "comparison", "visual", "code-example"}]
        if len("".join(prose).strip()) < 100 and not any(
                (b["type"] == "worked-example" and len(b["steps"]) >= 2) or
                (b["type"] == "comparison" and len(b["rows"]) >= 2) or b["type"] == "visual"
                for b in application):
            issues.append(f"{c['id']}의 짧은 개념 설명을 뒷받침할 전개된 사례·비교·탐구가 없음")
    if not {"worked-example", "code-example"} & kinds:
        issues.append("따라 해 볼 사례가 없음")
    if len(book.get("sourceMap", [])) > 1 and "comparison" not in kinds and not any(
        b.get("origin") == "종합 해석" and len(b.get("refs", [])) >= 2
        for c in book["concepts"] for b in c["blocks"]
    ):
        issues.append("자료 간 비교나 종합 판단이 없음")
    figures = [b for c in book["concepts"] for b in c["blocks"] if b["type"] == "visual"]
    expressive = any(b["kind"] in {"graphic", "coordination"} for b in figures)
    if book.get("visualStandard") == "relational":
        has_visual = expressive or any(c.get("lab") for c in book["concepts"])
    else:
        has_visual = bool(figures)
    if not has_visual and not str(book.get("visualRationale", "") or "").strip():
        issues.append("조작·관계 그림 또는 생략의 교육적 이유가 필요")
    if not any(q["type"] == "explain" for c in book["concepts"] for q in c["items"]):
        if not book.get("assessmentRationale"):
            issues.append("독립 설명·전이 과제 또는 동등한 평가의 근거가 필요")
    return issues


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("manifest", type=Path)
    args = cli.parse_args()
    try:
        from build_lesson import validate
        book = json.loads(args.manifest.read_text(encoding="utf-8-sig"))
        validate(book)
        if book.get("schemaVersion") != 2:
            cli.exit(2, "V2 원고가 필요합니다.\n")
        result = inspect(book)
        result["preflight"] = preflight(book)
        result["semanticReview"] = "별도 원문 대조 및 교육적 검토 필요"
        print(json.dumps(result, ensure_ascii=False, indent=2))
        raise SystemExit(1 if result["preflight"] else 0)
    except (KeyError, OSError, TypeError, ValueError) as exc:
        cli.exit(2, f"{exc}\n")
