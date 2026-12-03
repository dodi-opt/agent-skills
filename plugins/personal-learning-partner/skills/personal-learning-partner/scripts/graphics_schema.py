"""Validate declarative graphic models. Manuscripts cannot provide SVG, CSS or code."""
import re


def _text(obj, key, maximum=2000):
    value = obj.get(key) if isinstance(obj, dict) else None
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(f"graphic {key} must be nonempty text up to {maximum} characters")
    return value


def _id(obj, key="id"):
    value = _text(obj, key, 64)
    if not re.fullmatch(r"[a-z][a-z0-9-]*", value):
        raise ValueError(f"invalid graphic {key}")
    return value


def _rows(obj, key, low, high):
    rows = obj.get(key) if isinstance(obj, dict) else None
    if not isinstance(rows, list) or not low <= len(rows) <= high:
        raise ValueError(f"graphic {key} requires {low}..{high} entries")
    return rows


def _integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"graphic coordinate or size must be an integer in {low}..{high}")
    return value


def _records(obj, key, low, high):
    rows = _rows(obj, key, low, high)
    ids = {_id(r) for r in rows}
    if len(ids) != len(rows):
        raise ValueError(f"duplicate graphic identifier in {key}")
    return rows, ids


def _diagram(d):
    if not isinstance(d, dict):
        raise ValueError("graphic needs a diagram")
    width = _integer(d.get("width"), 140, 2000)
    height = _integer(d.get("height"), 90, 2400)
    nodes, ids = _records(d, "nodes", 2, 80)
    edges, edge_ids = _records(d, "edges", 1, 160)
    for n in nodes:
        _text(n, "label", 90)
        if "note" in n:
            _text(n, "note", 100)
        if _text(n, "role") not in {"input","work","check","output"}:
            raise ValueError("unknown graphic node role")
        w = _integer(n.get("w"), 24, width)
        half_height = 24 if "note" in n else 16
        _integer(n.get("x"), (w+1)//2, width-(w+1)//2)
        _integer(n.get("y"), half_height, height-half_height)
    adjacency = {key: set() for key in ids}
    for e in edges:
        src, dst = _id(e,"from"), _id(e,"to")
        if src not in ids or dst not in ids:
            raise ValueError("graphic edge needs existing endpoints")
        adjacency[src].add(dst)
        adjacency[dst].add(src)
        if not re.fullmatch("[nesw]{2}", _text(e,"ports")):
            raise ValueError("graphic ports require two compass sides")
        if _text(e, "style") not in {"flow","feedback","shortcut"}:
            raise ValueError("unknown graphic edge style")
        for pt in _rows(e, "via", 0, 20):
            if not isinstance(pt, list) or len(pt) != 2:
                raise ValueError("graphic waypoints require x,y")
            _integer(pt[0],0,width)
            _integer(pt[1],0,height)
        if "caption" in e:
            c = e["caption"]
            _text(c,"text",80)
            _integer(c.get("x"),0,width)
            _integer(c.get("y"),0,height)
    frontier = [nodes[0]["id"]]
    reached = set()
    while frontier:
        key = frontier.pop()
        if key not in reached:
            reached.add(key)
            frontier.extend(adjacency[key] - reached)
    if reached != ids:
        raise ValueError("graphic diagram contains disconnected components")
    return edge_ids


def _network(block):
    edges = _diagram(block.get("diagram"))
    if "legend" in block:
        _text(block,"legend")
    for p in _rows(block, "paths", 0, 16):
        _text(p,"label",80)
        _text(p,"detail")
        refs = _rows(p,"edges",1,len(edges))
        if any(not isinstance(r,str) or r not in edges for r in refs) or len(refs)!=len(set(refs)):
            raise ValueError("graphic path must use unique existing edge ids")


def _atlas(block):
    for panel in _rows(block,"panels",2,12):
        for key in ("title","subtitle","detail"):
            _text(panel,key)
        _diagram(panel.get("diagram"))


def _lifeline(block):
    actors, ids = _records(block,"actors",2,6)
    for actor in actors:
        _text(actor,"label",48)
    for event in _rows(block,"events",2,24):
        for key in ("title","label","detail"):
            _text(event,key)
        if "status" in event and _text(event,"status") not in {"pass", "failure"}:
            raise ValueError("unknown event result")
        signals = [event]
        if "handoff" in event:
            _text(event["handoff"],"label",80)
            signals.insert(0,event["handoff"])
            if event["handoff"].get("to") != event.get("from"):
                raise ValueError("graphic handoff must reach the actor of the next action")
        for signal in signals:
            if _id(signal,"from") not in ids or _id(signal,"to") not in ids:
                raise ValueError("graphic signal must reference listed actors")


def _tree(block):
    rows, ids = _records(block,"nodes",3,80)
    root = _id(block,"start")
    nodes = {n["id"]: n for n in rows}
    if root not in ids or "choices" not in nodes[root]:
        raise ValueError("graphic tree must start at a question")
    targets = []
    for n in rows:
        _text(n,"label",120)
        if "choices" not in n:
            _text(n,"detail")
            continue
        for choice in _rows(n,"choices",2,8):
            _text(choice,"label",120)
            targets.append(_id(choice,"to"))
    if len(set(targets)) != len(targets) or set(targets) != ids-{root}:
        raise ValueError("graphic tree needs one parent per nonroot node")
    seen = set()
    frontier = [root]
    while frontier:
        key = frontier.pop()
        seen.add(key)
        frontier.extend(c["to"] for c in nodes[key].get("choices", []))
    if seen != ids:
        raise ValueError("graphic tree contains unreachable branches")


def _gate(obj):
    for value in _rows(obj,"gate",3,3):
        if not isinstance(value,str) or not value.strip() or len(value)>60:
            raise ValueError("graphic gate needs three short labels")


def _safeguards(block):
    _text(block,"sourceNote")
    risks = _rows(block,"risks",2,6)
    if "gate" in block:
        _gate(block)
    for risk in risks:
        _text(risk,"label",80)
        _text(risk,"detail")
        if "gate" in risk or "gate" not in block:
            _gate(risk)
    for control in _rows(block,"controls",2,16):
        for key in ("label","scope","limit"):
            _text(control,key)
        for cell in _rows(control,"cells",len(risks),len(risks)):
            if not isinstance(cell,str) or cell not in {"guide","prevent","detect","enforce","judge","none"}:
                raise ValueError("unknown coverage role")


def validate_graphic(block):
    """Raise ValueError for invalid graphics; permit the book's provenance fields."""
    _id(block)
    if _text(block,"type") != "visual" or _text(block,"kind") != "graphic":
        raise ValueError("expected a graphic visual")
    for key in ("title","intro"):
        _text(block,key)
    registry = {"network":_network, "atlas":_atlas, "lifeline":_lifeline,
                "tree":_tree, "safeguards":_safeguards}
    model = _text(block,"model",50)
    if model not in registry:
        raise ValueError(f"unknown graphic model {model}")
    registry[model](block)
