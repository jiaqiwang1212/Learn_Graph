"""
Tarjan's SCC algorithm with step-by-step Graphviz visualization.

Graph is represented using networkx.DiGraph.
Each step is saved as a PNG in the `scc_steps/` directory.
Node labels show [discovery_index/lowlink_value].
Colors:
  grey   = unvisited
  orange = on DFS stack
  green  = popped (done)
  tinted = assigned to an SCC (unique color per component)
"""

import os
import networkx as nx
from graphviz import Digraph

SCC_PALETTE = [
    "#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4", "#FFEAA7",
    "#DDA0DD", "#98D8C8", "#F7DC6F", "#BB8FCE", "#82E0AA",
]

STATE_COLORS = {
    "unvisited": "#E0E0E0",
    "on_stack":  "#FF9500",
    "done":      "#4CAF50",
}


def _render(dot: Digraph, output_dir: str, step: list[int]) -> None:
    path = os.path.join(output_dir, f"step_{step[0]:03d}")
    dot.render(path, format="png", cleanup=True)
    step[0] += 1


def _build_dot(
    G: nx.DiGraph,
    index: dict,
    lowlinks: dict,
    node_state: dict,
    scc_colors: dict,
    stack: list,
    message: str,
    step_num: int,
    highlight_node=None,
    highlight_edge=None,
) -> Digraph:
    dot = Digraph()
    dot.attr(
        rankdir="LR",
        label=f"Step {step_num}: {message}\nStack: {stack}",
        labelloc="t",
        fontsize="14",
    )

    for node in G.nodes():
        idx = index.get(node, "?")
        low = lowlinks.get(node, "?")
        label = f"{node}\n[{idx}/{low}]"

        if node in scc_colors:
            fill = scc_colors[node]
            font = "black"
        elif node == highlight_node:
            fill = "#FF4444"
            font = "white"
        else:
            fill = STATE_COLORS[node_state[node]]
            font = "black"

        dot.node(str(node), label=label, style="filled",
                 fillcolor=fill, fontcolor=font, shape="circle")

    for u, v in G.edges():
        attrs = {}
        if highlight_edge == (u, v):
            attrs = {"color": "red", "penwidth": "2.5"}
        dot.edge(str(u), str(v), **attrs)

    return dot


def tarjan_visual(G: nx.DiGraph, output_dir: str = "scc_steps") -> list[list]:
    """
    Run Tarjan's SCC algorithm on a networkx DiGraph and emit one PNG per step.

    Returns list of SCCs (each SCC is a list of nodes).
    """
    os.makedirs(output_dir, exist_ok=True)

    index: dict = {}
    lowlinks: dict = {}
    on_stack: dict = {}
    stack: list = []
    counter: list[int] = [0]
    step: list[int] = [0]
    sccs: list[list] = []
    node_state = {n: "unvisited" for n in G.nodes()}
    scc_colors: dict = {}

    def emit(message, highlight_node=None, highlight_edge=None):
        dot = _build_dot(
            G, index, lowlinks, node_state, scc_colors,
            list(stack), message, step[0],
            highlight_node=highlight_node,
            highlight_edge=highlight_edge,
        )
        _render(dot, output_dir, step)

    def strongconnect(v):
        index[v] = counter[0]
        lowlinks[v] = counter[0]
        counter[0] += 1
        stack.append(v)
        on_stack[v] = True
        node_state[v] = "on_stack"
        emit(f"Visit {v} → index={index[v]}, lowlink={lowlinks[v]}", highlight_node=v)

        for w in G.successors(v):
            emit(f"Explore edge {v} → {w}", highlight_edge=(v, w))

            if w not in index:
                strongconnect(w)
                if lowlinks[w] < lowlinks[v]:
                    lowlinks[v] = lowlinks[w]
                emit(f"Return from {w}: lowlink[{v}]={lowlinks[v]}", highlight_node=v)

            elif on_stack.get(w, False):
                if index[w] < lowlinks[v]:
                    lowlinks[v] = index[w]
                emit(f"Back edge → {w}: lowlink[{v}]={lowlinks[v]}", highlight_node=v)

        # Root of an SCC?
        if lowlinks[v] == index[v]:
            scc: list = []
            while True:
                w = stack.pop()
                on_stack[w] = False
                node_state[w] = "done"
                scc.append(w)
                if w == v:
                    break
            sccs.append(scc)
            color = SCC_PALETTE[(len(sccs) - 1) % len(SCC_PALETTE)]
            for node in scc:
                scc_colors[node] = color
            emit(f"SCC #{len(sccs)} found: {scc}", highlight_node=v)

    emit("Initial graph")

    for v in G.nodes():
        if v not in index:
            strongconnect(v)

    emit(f"Done! {len(sccs)} SCCs found")
    return sccs


def render_final(G: nx.DiGraph, sccs: list[list], output_dir: str) -> None:
    """Render a clean final summary showing all SCCs as clusters."""
    dot = Digraph(comment="Final SCCs")
    dot.attr(rankdir="LR", label="Final Strongly Connected Components",
             labelloc="t", fontsize="18", compound="true")

    node_color: dict = {}
    for i, scc in enumerate(sccs):
        color = SCC_PALETTE[i % len(SCC_PALETTE)]
        for node in scc:
            node_color[node] = color

    for i, scc in enumerate(sccs):
        color = SCC_PALETTE[i % len(SCC_PALETTE)]
        with dot.subgraph(name=f"cluster_{i}") as c:
            c.attr(style="filled", fillcolor=color + "44",
                   label=f"SCC {i+1}", fontsize="12")
            for node in scc:
                c.node(str(node), str(node), style="filled",
                       fillcolor=node_color[node], shape="circle")

    for u, v in G.edges():
        dot.edge(str(u), str(v))

    path = os.path.join(output_dir, "final_result")
    dot.render(path, format="png", cleanup=True)
    print(f"Final result saved: {path}.png")


def main():
    # Build the graph with networkx DiGraph
    #   SCC-A: {0, 1, 2}   cycle 0→1→2→0
    #   SCC-B: {3, 4, 5}   cycle 3→4→5→3  (reachable from A via 2→3)
    #   SCC-C: {6, 7}      cycle 6→7→6    (reachable from B via 5→6)
    #   SCC-D: {8}         singleton      (reachable from B via 4→8)
    G = nx.DiGraph()
    G.add_edges_from([
        (0, 1), (1, 2), (2, 0),   # SCC A
        (2, 3),                    # A → B
        (3, 4), (4, 5), (5, 3),   # SCC B
        (4, 8),                    # B → D
        (5, 6),                    # B → C
        (6, 7), (7, 6),            # SCC C
    ])
    G.add_node(8)                  # SCC D (singleton, no outgoing edges)

    output_dir = "scc_steps"
    print(f"Running Tarjan's SCC — steps will be saved to ./{output_dir}/")
    print(f"Graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")

    sccs = tarjan_visual(G, output_dir=output_dir)

    print(f"\nFound {len(sccs)} Strongly Connected Component(s):")
    for i, scc in enumerate(sccs, 1):
        print(f"  SCC {i}: {sorted(scc)}")

    render_final(G, sccs, output_dir)
    print(f"\nAll PNGs saved in ./{output_dir}/")
    print("  step_000.png … step_NNN.png  — algorithm steps")
    print("  final_result.png             — annotated final graph")


if __name__ == "__main__":
    main()
