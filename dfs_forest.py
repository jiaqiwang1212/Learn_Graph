import os
import networkx as nx
import graphviz

DOT_BIN = '/data/wangjiaqi/Software/miniconda3/bin'

NODE_COLORS = {
    'white': '#ffffff',
    'gray':  '#aaaaaa',
    'black': '#333333',
}
NODE_FONT_COLORS = {
    'white': '#000000',
    'gray':  '#000000',
    'black': '#ffffff',
}


def build_dfs_forest(G: nx.DiGraph, start_nodes=None):
    pre = {}
    edge_types = {}
    snapshots = []  # list of (event_label, color_dict, D_edges_so_far)

    D = nx.DiGraph()
    D.add_nodes_from(G.nodes())

    i = 1
    color = {v: 'white' for v in G.nodes()}

    def snapshot(label):
        snapshots.append((label, dict(color), list(D.edges())))

    def DFW(x):
        nonlocal i
        color[x] = 'gray'
        pre[x] = i
        i += 1
        snapshot(f'enter {x}  (pre={pre[x]-1+1})')

        for y in G.successors(x):
            if color[y] == 'white':
                edge_types[(x, y)] = 'tree'
                D.add_edge(x, y)
                DFW(y)
            elif color[y] == 'gray':
                edge_types[(x, y)] = 'back'
            elif pre[y] > pre[x]:
                edge_types[(x, y)] = 'forward'
            else:
                edge_types[(x, y)] = 'cross'

        color[x] = 'black'
        snapshot(f'finish {x}')

    node_order = G.nodes() if start_nodes is None else (
        list(start_nodes) + [n for n in G.nodes() if n not in start_nodes]
    )

    snapshot('start')
    for x in node_order:
        if color[x] == 'white':
            DFW(x)

    return D, pre, edge_types, snapshots


def draw_original_graph(G, edge_types, pre, output_path='original_graph'):
    edge_color_map = {
        'tree':    '#2ecc71',
        'back':    '#e74c3c',
        'forward': '#3498db',
        'cross':   '#f39c12',
    }

    dot = graphviz.Digraph(name='Original Graph',
                           graph_attr={'rankdir': 'LR',
                                       'label': 'Original Graph — Edge Types',
                                       'fontsize': '14'})

    for node in G.nodes():
        dot.node(str(node), label=f'{node}\npre={pre[node]}',
                 shape='circle', style='filled', fillcolor='#aed6f1')

    for u, v in G.edges():
        etype = edge_types.get((u, v), 'unknown')
        color = edge_color_map.get(etype, 'gray')
        dot.edge(str(u), str(v), label=etype, color=color,
                 fontcolor=color, penwidth='2')

    dot.render(output_path, format='png', cleanup=True)
    print(f'Saved original graph -> {output_path}.png')


def draw_dfs_forest(D, pre, output_path='dfs_forest'):
    dot = graphviz.Digraph(name='DFS Forest',
                           graph_attr={'rankdir': 'TB',
                                       'label': 'DFS Spanning Forest',
                                       'fontsize': '14'})

    for node in D.nodes():
        dot.node(str(node), label=f'{node}\npre={pre[node]}',
                 shape='circle', style='filled', fillcolor='#a9dfbf')

    for u, v in D.edges():
        dot.edge(str(u), str(v), color='#27ae60', penwidth='2')

    dot.render(output_path, format='png', cleanup=True)
    print(f'Saved DFS forest     -> {output_path}.png')


def draw_dfs_steps(G, pre, edge_types, snapshots, output_dir='steps'):
    os.makedirs(output_dir, exist_ok=True)

    edge_color_map = {
        'tree':    '#2ecc71',
        'back':    '#e74c3c',
        'forward': '#3498db',
        'cross':   '#f39c12',
    }

    legend = 'white=unvisited | gray=in stack | black=finished'

    for step, (label, color_state, tree_edges) in enumerate(snapshots):
        dot = graphviz.Digraph(
            graph_attr={
                'rankdir': 'LR',
                'label': f'Step {step}: {label}\\n{legend}',
                'fontsize': '13',
                'labelloc': 't',
            }
        )

        for node in G.nodes():
            c = color_state[node]
            pre_str = f'\\npre={pre[node]}' if node in pre else ''
            dot.node(str(node),
                     label=f'{node}{pre_str}\\n({c})',
                     shape='circle',
                     style='filled',
                     fillcolor=NODE_COLORS[c],
                     fontcolor=NODE_FONT_COLORS[c],
                     penwidth='2')

        for u, v in G.edges():
            etype = edge_types.get((u, v))
            if (u, v) in tree_edges:
                dot.edge(str(u), str(v), color='#2ecc71', penwidth='3', label='tree')
            elif etype:
                ec = edge_color_map.get(etype, 'gray')
                dot.edge(str(u), str(v), color=ec, penwidth='1.5',
                         label=etype, style='dashed')
            else:
                dot.edge(str(u), str(v), color='#cccccc', penwidth='1')

        out = os.path.join(output_dir, f'step_{step:02d}')
        dot.render(out, format='png', cleanup=True)

    print(f'Saved {len(snapshots)} step PNGs -> {output_dir}/')


if __name__ == '__main__':
    os.environ['PATH'] = DOT_BIN + ':' + os.environ.get('PATH', '')

    # Single-tree example
    G1 = nx.DiGraph()
    G1.add_nodes_from(['A', 'B', 'C', 'D', 'E'])
    G1.add_edges_from([('A', 'B'), ('A', 'C'), ('B', 'D'), ('C', 'D'), ('C', 'E'), ('E', 'A')])

    D1, pre1, edge_types1, snapshots1 = build_dfs_forest(G1)
    print('=== Single-tree graph ===')
    draw_original_graph(G1, edge_types1, pre1, output_path='original_graph')
    draw_dfs_forest(D1, pre1, output_path='dfs_forest')
    draw_dfs_steps(G1, pre1, edge_types1, snapshots1, output_dir='steps')

    # Multi-tree example
    G2 = nx.DiGraph()
    G2.add_edges_from([
        ('A', 'B'), ('A', 'C'), ('B', 'D'),
        ('E', 'F'), ('F', 'G'), ('F', 'H'),
        ('I', 'J'), ('J', 'I'),
    ])

    D2, pre2, edge_types2, snapshots2 = build_dfs_forest(G2)
    print('\n=== Multi-tree graph ===')
    draw_original_graph(G2, edge_types2, pre2, output_path='multi_original_graph')
    draw_dfs_forest(D2, pre2, output_path='multi_dfs_forest')
    draw_dfs_steps(G2, pre2, edge_types2, snapshots2, output_dir='multi_steps')
