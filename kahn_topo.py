import collections
import networkx as nx
import graphviz

# ── Graph ────────────────────────────────────────────────────────────────────
# Example DAG representing a build/task dependency graph:
#   A → C, A → D
#   B → D, B → E
#   C → F
#   D → F
#   E → F
# Topological order must ensure every dependency comes before its dependent.

G = nx.DiGraph()
edges = [
    ("A", "C"), ("A", "D"),
    ("B", "D"), ("B", "E"),
    ("C", "F"),
    ("D", "F"),
    ("E", "F"),
]
G.add_edges_from(edges)

# ── Kahn's Algorithm ─────────────────────────────────────────────────────────
def kahn(g: nx.DiGraph) -> tuple[list[str], list[tuple[dict[str, int], str]]]:
    in_degree = {v: g.in_degree(v) for v in g.nodes()}
    queue = collections.deque(v for v, d in in_degree.items() if d == 0)
    order = []
    steps = []          # (snapshot of in-degrees, node just processed)

    while queue:
        node = queue.popleft()
        order.append(node)
        steps.append((dict(in_degree), node))

        for nbr in g.successors(node):
            in_degree[nbr] -= 1
            if in_degree[nbr] == 0:
                queue.append(nbr)

    if len(order) != len(g.nodes()):
        raise ValueError("Graph contains a cycle — topological sort impossible")

    return order, steps


order, steps = kahn(G)

print("Topological order:", " → ".join(order))
print()
print("Step-by-step processing:")
for i, (in_deg_snapshot, node) in enumerate(steps, 1):
    zero_nodes = [v for v, d in in_deg_snapshot.items() if d == 0]
    print(f"  Step {i}: pick '{node}'  (in-degree=0 nodes at this point: {sorted(zero_nodes)})")

# ── Visualisation ─────────────────────────────────────────────────────────────
def render_graph(g: nx.DiGraph, highlight: list[str], filename: str, title: str):
    dot = graphviz.Digraph(comment=title)
    dot.attr(label=title, fontsize="14", labelloc="t")
    dot.attr("node", shape="circle", style="filled")

    for v in g.nodes():
        if v in highlight:
            dot.node(v, fillcolor="lightgreen")
        else:
            dot.node(v, fillcolor="lightblue")

    for u, v in g.edges():
        dot.edge(u, v)

    dot.render(filename, format="png", cleanup=True)


# Original graph
render_graph(G, [], "/data/wangjiaqi/Learn_Graph/kahn_original", "Original DAG")

# Final result — all nodes processed
render_graph(G, order, "/data/wangjiaqi/Learn_Graph/kahn_result",
             f"Topological Order: {' → '.join(order)}")

print()
print("Images saved:")
print("  kahn_original.png  — original DAG")
print("  kahn_result.png    — nodes highlighted in processing order")

# ── Kahn's Algorithm (visited-based) ─────────────────────────────────────────
# Instead of decrementing in-degree counts, a neighbor is enqueued once ALL
# its predecessors appear in the `visited` set.
def kahn_visited(g: nx.DiGraph) -> tuple[list[str], list[tuple[set[str], str]]]:
    visited: set[str] = set()
    queue = collections.deque(v for v in g.nodes() if g.in_degree(v) == 0)
    order: list[str] = []
    steps: list[tuple[set[str], str]] = []

    while queue:
        node = queue.popleft()
        if node in visited:
            continue
        visited.add(node)
        order.append(node)
        steps.append((set(visited), node))

        for nbr in g.successors(node):
            # ready only when every predecessor has been visited
            if all(pred in visited for pred in g.predecessors(nbr)):
                queue.append(nbr)

    if len(order) != len(g.nodes()):
        raise ValueError("Graph contains a cycle — topological sort impossible")

    return order, steps


print()
print("=" * 60)
print("Visited-based version")
print("=" * 60)

order_v, steps_v = kahn_visited(G)

print("Topological order:", " → ".join(order_v))
print()
print("Step-by-step processing:")
for i, (visited_snapshot, node) in enumerate(steps_v, 1):
    print(f"  Step {i}: pick '{node}'  (visited so far: {sorted(visited_snapshot)})")
