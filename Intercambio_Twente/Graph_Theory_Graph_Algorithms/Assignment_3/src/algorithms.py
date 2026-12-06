# To follow the processing
from tqdm import tqdm

def load_graph(filename):
    print("Building graph from dataset...")

    edges = []
    nodes = set()

    metadata_num_nodes = None
    metadata_num_edges = None

    # Read edges and collect node IDs
    with open(filename, "r") as file:
        for line in tqdm(file, desc="Reading edges"):
            # To collect the metadata
            if line.startswith("#"):
                if "Nodes:" in line and "Edges:" in line:
                    parts = line.split()
                    metadata_num_nodes = int(parts[2])
                    metadata_num_edges = int(parts[4])
                continue

            if not line.strip():
                continue

            source, target = map(int, line.split())

            edges.append((source, target))
            nodes.add(source)
            nodes.add(target)

    if metadata_num_nodes is None or metadata_num_edges is None:
        raise ValueError("Could not find node and edge counts in dataset metadata.")

    # Map original IDs to contiguous indices
    # The dataset has IDs bigger than the amount of nodes, creating this necessity
    node_ids = sorted(nodes)
    node_to_idx = {node: i for i, node in enumerate(node_ids)}

    num_nodes = len(node_ids)

    # Initialize adjacency lists
    # There are way less edges than there would be values in a dense matrix
    # Using this lists allows to preserve memory
    in_neighbors = [[] for _ in range(num_nodes)]
    out_neighbors = [[] for _ in range(num_nodes)]

    # Build graph
    for source, target in tqdm(edges, desc="Building graph"):
        u = node_to_idx[source]
        v = node_to_idx[target]

        out_neighbors[u].append(v)
        in_neighbors[v].append(u)

    # Calculate degrees
    in_degree = [len(neighbors) for neighbors in in_neighbors]
    out_degree = [len(neighbors) for neighbors in out_neighbors]

    graph = {
        "num_nodes": num_nodes,
        "num_edges": len(edges),
        "metadata_num_nodes": metadata_num_nodes,
        "metadata_num_edges": metadata_num_edges,
        "node_ids": node_ids,
        "node_to_idx": node_to_idx,
        "in_neighbors": in_neighbors,
        "out_neighbors": out_neighbors,
        "in_degree": in_degree,
        "out_degree": out_degree
    }

    print("\nGraph construction validation:")
    print(f"Metadata nodes: {metadata_num_nodes:,}")
    print(f"Actual nodes:   {num_nodes:,}")
    print(f"Metadata edges: {metadata_num_edges:,}")
    print(f"Actual edges:   {len(edges):,}")

    return graph

def hits(graph, max_iter=100, tol=1e-8):
    n = graph["num_nodes"]
    in_neighbors = graph["in_neighbors"]
    out_neighbors = graph["out_neighbors"]

    # Initialize scores
    hubs = [1.0] * n
    authorities = [1.0] * n

    for iteration in tqdm(range(max_iter), desc="HITS"):
        # Update authority scores
        new_authorities = [0.0] * n

        for u in range(n):
            for v in in_neighbors[u]:
                new_authorities[u] += hubs[v]

        # Normalize authority scores
        norm = sum(new_authorities)

        if norm > 0:
            new_authorities = [a / norm for a in new_authorities]

        # Update hub scores using new authority scores
        new_hubs = [0.0] * n

        for u in range(n):
            for v in out_neighbors[u]:
                new_hubs[u] += new_authorities[v]

        # Normalize hub scores
        norm = sum(new_hubs)

        if norm > 0:
            new_hubs = [h / norm for h in new_hubs]

        # Check convergence
        auth_diff = sum(
            abs(new_authorities[i] - authorities[i])
            for i in range(n)
        )

        hub_diff = sum(
            abs(new_hubs[i] - hubs[i])
            for i in range(n)
        )

        authorities = new_authorities
        hubs = new_hubs

        if max(auth_diff, hub_diff) < tol:
            print(f"Converged after {iteration + 1} iterations.")
            break

    else:
        print(f"Did not converge after {max_iter} iterations.")

    return {
        "authorities": authorities,
        "hubs": hubs,
        "iterations": iteration + 1
    }

def pagerank(graph, damping=0.85, max_iter=100, tol=1e-8):
    n = graph["num_nodes"]
    out_neighbors = graph["out_neighbors"]
    out_degree = graph["out_degree"]

    # Initialize PageRank uniformly
    ranks = [1.0 / n] * n

    for iteration in tqdm(range(max_iter), desc="PageRank"):
        # Teleportation contribution
        base = (1 - damping) / n
        new_ranks = [base] * n

        # Distribute PageRank
        for u in range(n):
            if out_degree[u] == 0:
                # Dangling node passes all its PageRank to itself
                new_ranks[u] += damping * ranks[u]

            else:
                # Divide PageRank equally among outgoing links
                contribution = damping * ranks[u] / out_degree[u]

                for v in out_neighbors[u]:
                    new_ranks[v] += contribution

        # Check convergence
        diff = sum(
            abs(new_ranks[i] - ranks[i])
            for i in range(n)
        )

        ranks = new_ranks

        if diff < tol:
            print(f"Converged after {iteration + 1} iterations.")
            break

    else:
        print(f"Did not converge after {max_iter} iterations.")

    return {
        "ranks": ranks,
        "iterations": iteration + 1
    }


def get_top_nodes(scores, graph, k=10):
    # Sort and get the top k nodes with highest scores
    top_indices = sorted(
        range(graph["num_nodes"]),
        key=lambda i: scores[i],
        reverse=True
    )[:k]

    return [
        (graph["node_ids"][i], scores[i])
        for i in top_indices
    ]

def get_top_pages(graph, hits_results, pagerank_results, k=10):
    # Gets the top k nodes of each algorithm
    top_hubs = get_top_nodes(
        hits_results["hubs"], graph, k
    )
    top_authorities = get_top_nodes(
        hits_results["authorities"], graph, k
    )
    top_pagerank = get_top_nodes(
        pagerank_results["ranks"], graph, k
    )

    return {
        "hub": top_hubs,
        "authority": top_authorities,
        "pagerank": top_pagerank
    }

def get_X_hop_neighborhood(graph, top_pages, max_hops, direction="both"):
    # Convert original IDs to internal indices
    seeds = set()

    for pages in top_pages.values():
        seeds.update(graph["node_to_idx"][node] for node, score in pages)

    visited = set(seeds)
    current_layer = seeds.copy()

    # Expand neighborhood up to X steps
    for _ in range(max_hops):
        next_layer = set()

        for u in current_layer:

            if direction in ("both", "out"):
                next_layer.update(graph["out_neighbors"][u])

            if direction in ("both", "in"):
                next_layer.update(graph["in_neighbors"][u])

        # Removes duplicates
        next_layer -= visited

        visited.update(next_layer)
        current_layer = next_layer

    return visited