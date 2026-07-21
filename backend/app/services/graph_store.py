"""NetworkX graph store with tenant namespacing.

Each namespace gets its own MultiDiGraph + its own persistence file.
namespace=None preserves the legacy single-graph behaviour the original
demo routes depend on."""
from __future__ import annotations
import json
import os
from pathlib import Path
from typing import Any, Optional
import networkx as nx
from ..config import settings

_graphs: dict[str | None, nx.MultiDiGraph] = {}


def _path_for(namespace: Optional[str]) -> str:
    if namespace is None or namespace == "":
        return settings.graph_path  # legacy default file
    safe = "".join(c if c.isalnum() or c in "_-" else "_" for c in namespace)
    return str(Path(settings.graph_path).with_name(f"graph_{safe}.json"))


def _load(namespace: Optional[str] = None) -> nx.MultiDiGraph:
    if namespace in _graphs:
        return _graphs[namespace]
    g = nx.MultiDiGraph()
    path = _path_for(namespace)
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for n in data.get("nodes", []):
                g.add_node(n["id"], **{k: v for k, v in n.items() if k != "id"})
            for e in data.get("edges", []):
                g.add_edge(e["source"], e["target"], key=e.get("key"), **{
                    k: v for k, v in e.items() if k not in ("source", "target", "key")
                })
        except Exception:
            pass
    _graphs[namespace] = g
    return g


def _save(namespace: Optional[str] = None) -> None:
    g = _load(namespace)
    nodes = [{"id": n, **g.nodes[n]} for n in g.nodes]
    edges = []
    for u, v, k, d in g.edges(keys=True, data=True):
        edges.append({"source": u, "target": v, "key": k, **d})
    with open(_path_for(namespace), "w", encoding="utf-8") as f:
        json.dump({"nodes": nodes, "edges": edges}, f, indent=2, default=str)


def add_node(node_id: str, namespace: Optional[str] = None, **attrs: Any) -> None:
    g = _load(namespace)
    if g.has_node(node_id):
        g.nodes[node_id].update(attrs)
    else:
        g.add_node(node_id, **attrs)
    _save(namespace)


def add_edge(source: str, target: str, relation: str, namespace: Optional[str] = None, **attrs: Any) -> None:
    g = _load(namespace)
    g.add_edge(source, target, key=relation, relation=relation, **attrs)
    _save(namespace)


def neighbors(node_id: str, depth: int = 1, namespace: Optional[str] = None) -> dict[str, Any]:
    g = _load(namespace)
    if not g.has_node(node_id):
        return {"nodes": [], "edges": []}
    visited = {node_id}
    frontier = {node_id}
    for _ in range(depth):
        nxt = set()
        for n in frontier:
            nxt.update(g.successors(n))
            nxt.update(g.predecessors(n))
        nxt -= visited
        visited |= nxt
        frontier = nxt
    sub = g.subgraph(visited)
    nodes = [{"id": n, **sub.nodes[n]} for n in sub.nodes]
    edges = []
    for u, v, k, d in sub.edges(keys=True, data=True):
        edges.append({"source": u, "target": v, "relation": d.get("relation", k),
                      **{kk: vv for kk, vv in d.items() if kk != "relation"}})
    return {"nodes": nodes, "edges": edges}


def all_graph(namespace: Optional[str] = None) -> dict[str, Any]:
    g = _load(namespace)
    nodes = [{"id": n, **g.nodes[n]} for n in g.nodes]
    edges = []
    for u, v, k, d in g.edges(keys=True, data=True):
        edges.append({"source": u, "target": v, "relation": d.get("relation", k),
                      **{kk: vv for kk, vv in d.items() if kk != "relation"}})
    return {"nodes": nodes, "edges": edges}


def stats(namespace: Optional[str] = None) -> dict[str, int]:
    g = _load(namespace)
    return {"nodes": g.number_of_nodes(), "edges": g.number_of_edges()}


def find_path(source: str, target: str, namespace: Optional[str] = None) -> list[str]:
    g = _load(namespace)
    if not (g.has_node(source) and g.has_node(target)):
        return []
    try:
        return nx.shortest_path(g.to_undirected(), source=source, target=target)
    except Exception:
        return []


def downstream_impact(node_id: str, max_depth: int = 3, namespace: Optional[str] = None) -> list[dict[str, Any]]:
    g = _load(namespace)
    if not g.has_node(node_id):
        return []
    impacted: list[dict[str, Any]] = []
    visited = {node_id}
    frontier = [(node_id, 0)]
    while frontier:
        cur, d = frontier.pop(0)
        if d >= max_depth:
            continue
        for nbr in list(g.successors(cur)) + list(g.predecessors(cur)):
            if nbr in visited:
                continue
            edge_data = {}
            if g.has_edge(cur, nbr):
                edge_data = list(g.get_edge_data(cur, nbr).values())[0]
            elif g.has_edge(nbr, cur):
                edge_data = list(g.get_edge_data(nbr, cur).values())[0]
            impacted.append({
                "node": nbr, "attrs": g.nodes[nbr],
                "depth": d + 1, "via": cur,
                "relation": edge_data.get("relation", ""),
            })
            visited.add(nbr)
            frontier.append((nbr, d + 1))
    return impacted


def reset(namespace: Optional[str] = None) -> None:
    _graphs[namespace] = nx.MultiDiGraph()
    _save(namespace)


def reload_from_disk(namespace: Optional[str] = None) -> None:
    if namespace in _graphs:
        del _graphs[namespace]
    _load(namespace)


def list_namespaces() -> list[dict]:
    """Platform admin view: every active graph + its size."""
    out = []
    for ns in _graphs:
        s = stats(ns)
        out.append({"namespace": ns or "(default)", **s})
    return out
