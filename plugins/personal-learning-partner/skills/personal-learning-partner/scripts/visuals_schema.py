"""Validate data-driven visual blocks before embedding them in a workbook."""
import re


def _text(obj, *keys):
    if not isinstance(obj, dict) or any(
            not isinstance(obj.get(k), str) or not obj[k].strip() for k in keys):
        raise ValueError(f"visual requires text fields {', '.join(keys)}")


def _rows(obj, key, low, high):
    rows = obj.get(key)
    if not isinstance(rows, list) or not low <= len(rows) <= high:
        raise ValueError(f"visual {key} requires {low}..{high} entries")
    return rows


def _id(obj):
    _text(obj, "id")
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,63}", obj["id"]):
        raise ValueError("invalid visual identifier")


def _integer(obj, key, minimum, maximum):
    value = obj.get(key)
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"visual {key} must be an integer in {minimum}..{maximum}")
    return value


def _decision(block):
    _text(block, "start")
    nodes = {}
    links = []
    for node in _rows(block, "nodes", 3, 100):
        _id(node)
        if node["id"] in nodes:
            raise ValueError("duplicate decision node")
        nodes[node["id"]] = node
        if "choices" in node:
            _text(node, "question")
            for choice in _rows(node, "choices", 2, 8):
                _text(choice, "label", "to")
                links.append(choice["to"])
        else:
            _text(node, "label", "detail")
    start = block["start"]
    if start not in nodes or "choices" not in nodes[start]:
        raise ValueError("decision must start at a question")
    if len(set(links)) != len(links) or set(links) != nodes.keys() - {start}:
        raise ValueError("decision links must form a rooted tree")
    stack, visited = [start], set()
    while stack:
        key = stack.pop()
        visited.add(key)
        stack.extend(c["to"] for c in nodes[key].get("choices", []))
    if visited != nodes.keys():
        raise ValueError("unreachable decision node")


def validate_visual(block):
    """Raise ValueError on invalid visual data. Extra provenance fields are allowed."""
    _text(block, "type", "id", "title", "intro", "kind")
    _id(block)
    kind = block["kind"]
    if "reading" in block:
        _text(block, "reading")
    if block["type"] != "visual":
        raise ValueError("expected visual block")
    if kind == "graphic":
        from graphics_schema import validate_graphic
        validate_graphic(block)
    elif kind == "map":
        _text(block, "feedback")
        nodes = _rows(block, "nodes", 2, 8)
        for i, node in enumerate(nodes):
            _text(node, "label", "summary", "detail")
            if i < len(nodes) - 1:
                _text(node, "link")
    elif kind == "decision":
        _decision(block)
    elif kind == "sequence":
        for frame in _rows(block, "frames", 2, 15):
            _text(frame, "label", "actor", "action", "evidence")
    elif kind == "coordination":
        _text(block, "assumptions", "limit")
        max_task = _integer(block, "maxTask", 1, 120)
        max_cost = _integer(block, "maxOverhead", 1, 240)
        _integer(block, "overhead", 0, max_cost)
        for task in _rows(block, "tasks", 2, 2):
            _text(task, "label")
            _integer(task, "minutes", 1, max_task)
    else:
        raise ValueError(f"unknown visual kind {kind}")
