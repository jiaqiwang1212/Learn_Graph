import networkx as nx


def depth_first_walk(G: nx.DiGraph, start_nodes=None):
    """
    按 Tarjan 书里的 Algorithm A 对有向图 G 做一次 depth-first walk，
    返回：
        D     : 深度优先生成森林（nx.DiGraph）
        pre   : 先序编号 dict[node] -> int
        rpost : 反后序编号 dict[node] -> int

    参数：
        G: 有向图
        start_nodes: 指定优先遍历的节点列表，None 则按图的节点顺序
    """
    # 初始化
    visited = {v: False for v in G.nodes()}
    pre = {}
    rpost = {}

    # 生成森林 D：包含所有结点，只加 DFS 中的树边
    D = nx.DiGraph()
    D.add_nodes_from(G.nodes())

    # i 从 1 开始递增，j 从 n 开始递减
    i = 1
    j = G.number_of_nodes()

    def DFW(x):
        nonlocal i, j
        visited[x] = True
        pre[x] = i
        i += 1

        # 遍历所有后继（出邻接点）
        for y in G.successors(x):
            if not visited[y]:
                # 树边加入生成森林
                D.add_edge(x, y)
                DFW(y)

        # 回溯时写反后序编号
        rpost[x] = j
        j -= 1

    # 确定遍历顺序
    if start_nodes is None:
        node_order = G.nodes()
    else:
        # 先遍历指定节点，再遍历其余节点
        remaining = [n for n in G.nodes() if n not in start_nodes]
        node_order = list(start_nodes) + remaining

    # 外层 DFWalk：可能是森林，所以要从所有未访问结点出发
    for x in node_order:
        if not visited[x]:
            DFW(x)

    return D, pre, rpost


if __name__ == "__main__":
    G = nx.DiGraph()
    # 添加节点
    G.add_nodes_from(["A", "B", "C", "D", "E"])

    # 添加边
    edges = [("A", "B"), ("A", "C"), ("B", "D"), ("C", "D"), ("C", "E"), ("E", "A")]
    G.add_edges_from(edges)

    D, pre, rpost = depth_first_walk(G, "B")

    components = list(nx.weakly_connected_components(D))
    print("弱连通分量：", components)

    # 为每个分量创建子图
    subgraphs = []
    for component in components:
        subgraph = D.subgraph(component).copy()
        subgraphs.append(subgraph)
        print(f"子图节点：{list(subgraph.nodes())}, 边：{list(subgraph.edges())}")

    print("深度优先生成森林 D 的边：", list(D.edges()))
    print("pre 先序编号：", pre)
    print("rpost 反后序编号：", rpost)
