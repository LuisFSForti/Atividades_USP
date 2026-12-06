# Plotting libraries
import igraph as ig
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from src.algorithms import get_X_hop_neighborhood

# ============================ Graph analysis ============================

def plot_degree_distribution(graph, filename=None):
    in_degrees = graph["in_degree"]
    out_degrees = graph["out_degree"]

    fig, axes = plt.subplots(1, 2, figsize=(16, 6))

    # In-degree distribution
    axes[0].hist(in_degrees, bins=50, edgecolor="black")
    axes[0].set_title("In-degree Distribution")
    axes[0].set_xlabel("In-degree")
    axes[0].set_ylabel("Number of Nodes")
    axes[0].set_yscale("log")
    axes[0].grid(axis="y", alpha=0.3)

    # Out-degree distribution
    axes[1].hist(out_degrees, bins=50, edgecolor="black")
    axes[1].set_title("Out-degree Distribution")
    axes[1].set_xlabel("Out-degree")
    axes[1].set_ylabel("Number of Nodes")
    axes[1].set_yscale("log")
    axes[1].grid(axis="y", alpha=0.3)

    fig.suptitle("Degree Distributions of the Web Graph", fontsize=16)
    plt.tight_layout()

    if filename:
        fig.savefig(filename, dpi=150, bbox_inches="tight")
        print("Plot saved:", filename)

    plt.close(fig)

# ============================ HITS and PageRank ============================

def get_highlighted_nodes(graph, top_pages):
    # Convert ranked (node, score) pairs to internal node indices.
    hub_nodes = {
        graph["node_to_idx"][node]
        for node, score in top_pages["hub"]
    }

    authority_nodes = {
        graph["node_to_idx"][node]
        for node, score in top_pages["authority"]
    }

    pagerank_nodes = {
        graph["node_to_idx"][node]
        for node, score in top_pages["pagerank"]
    }

    return hub_nodes, authority_nodes, pagerank_nodes


def get_visualization_style(selected, hub_nodes, authority_nodes, pagerank_nodes, vertex_size_other=5):
    highlighted = hub_nodes | authority_nodes | pagerank_nodes

    colors = []
    sizes = []

    for u in selected:
        is_hub = u in hub_nodes
        is_authority = u in authority_nodes
        is_pagerank = u in pagerank_nodes

        if sum([is_hub, is_authority, is_pagerank]) > 1:
            colors.append("purple")
        elif is_hub:
            colors.append("red")
        elif is_authority:
            colors.append("blue")
        elif is_pagerank:
            colors.append("green")
        else:
            colors.append("lightgray")

        sizes.append(18 if u in highlighted else vertex_size_other)

    # What order should the nodes be drawn, so that the highlighted ones go over the others
    vertex_order = (
        [i for i, u in enumerate(selected) if u not in highlighted]
        + [i for i, u in enumerate(selected) if u in highlighted]
    )

    return colors, sizes, vertex_order


def add_visualization_legend(ax, title="Node categories"):
    legend_elements = [
        Line2D([0], [0], marker='o', color='w',
               label='Top 10 Hubs',
               markerfacecolor='red', markersize=10),

        Line2D([0], [0], marker='o', color='w',
               label='Top 10 Authorities',
               markerfacecolor='blue', markersize=10),

        Line2D([0], [0], marker='o', color='w',
               label='Top 10 PageRank',
               markerfacecolor='green', markersize=10),

        Line2D([0], [0], marker='o', color='w',
               label='Multiple rankings',
               markerfacecolor='purple', markersize=10),

        Line2D([0], [0], marker='o', color='w',
               label='Other pages',
               markerfacecolor='lightgray', markersize=10)
    ]

    ax.legend(
        handles=legend_elements,
        loc='upper right',
        title=title,
        fontsize=11,
        title_fontsize=12
    )


def visualize_rankings(graph, top_pages, max_hops, filename, direction="both", 
                       max_nodes=3000, max_edges=20000):
    hub_nodes, authority_nodes, pagerank_nodes = get_highlighted_nodes(
        graph, top_pages
    )

    highlighted = hub_nodes | authority_nodes | pagerank_nodes

    # Get the X-hop neighborhood
    selected_set = get_X_hop_neighborhood(
        graph, top_pages, max_hops, direction
    )

    neighborhood_size = len(selected_set)

    # Limit nodes while preserving all highlighted pages
    if len(selected_set) > max_nodes:
        non_highlighted = list(selected_set - highlighted)

        selected_set = highlighted | set(
            non_highlighted[:max(0, max_nodes - len(highlighted))]
        )

    selected = list(selected_set)

    # Map internal indices to local igraph indices
    local_idx = {
        node: i for i, node in enumerate(selected)
    }

    # Extract edges between selected nodes
    edges = []

    for u in selected:
        for v in graph["out_neighbors"][u]:
            if v in selected_set:
                edges.append((local_idx[u], local_idx[v]))

                if len(edges) >= max_edges:
                    break

        if len(edges) >= max_edges:
            break

    # Create visualization graph
    g = ig.Graph(
        n=len(selected),
        edges=edges,
        directed=True
    )

    colors, sizes, vertex_order = get_visualization_style(
        selected, hub_nodes, authority_nodes, pagerank_nodes
    )

    # Calculate layout
    layout = g.layout_auto()

    visual_style = {
        "layout": layout,
        "vertex_color": colors,
        "vertex_size": sizes,
        "edge_color": "gray",
        "edge_width": 0.5,
        "edge_arrow_size": 0.3,
        "vertex_order": vertex_order,
        "bbox": (1600, 1200),
        "margin": 60
    }

    fig, ax = plt.subplots(figsize=(16, 12))

    ig.plot(g, target=ax, **visual_style)

    add_visualization_legend(ax)

    ax.set_title(
        f"Web Graph – HITS and PageRank - Max Hops = {max_hops}",
        fontsize=16
    )

    fig.savefig(filename, dpi=100)
    plt.close(fig)

    print("Visualization saved:", filename)
    print("Highlighted pages:", len(highlighted))
    print("Neighborhood nodes:", neighborhood_size)
    print("Displayed nodes:", len(selected))
    print("Displayed edges:", len(edges))
    print("Maximum hops:", max_hops)


def visualize_full_graph(graph, top_pages, filename):
    hub_nodes, authority_nodes, pagerank_nodes = get_highlighted_nodes(
        graph, top_pages
    )

    highlighted = hub_nodes | authority_nodes | pagerank_nodes

    num_nodes = graph["num_nodes"]

    # Build the complete edge list
    edges = []

    for u in range(num_nodes):
        for v in graph["out_neighbors"][u]:
            edges.append((u, v))

    # Create the complete directed graph
    g = ig.Graph(
        n=num_nodes,
        edges=edges,
        directed=True
    )

    selected = list(range(num_nodes))

    colors, sizes, vertex_order = get_visualization_style(
        selected, hub_nodes, authority_nodes, pagerank_nodes,
        vertex_size_other=1
    )

    # Calculate layout
    layout = g.layout_drl()

    visual_style = {
        "layout": layout,
        "vertex_color": colors,
        "vertex_size": sizes,
        "edge_color": "gray",
        "edge_width": 0.1,
        "edge_arrow_size": 0.1,
        "vertex_order": vertex_order,
        "bbox": (1600, 1200),
        "margin": 50
    }

    fig, ax = plt.subplots(figsize=(16, 12))

    # Important: use ax, not filename, to include the legend and title
    ig.plot(g, target=ax, **visual_style)

    add_visualization_legend(ax)

    ax.set_title("Web Graph – HITS and PageRank", fontsize=16)

    fig.savefig(filename, dpi=100)
    plt.close(fig)

    print("Visualization saved:", filename)
    print("Highlighted pages:", len(highlighted))
    print("Total nodes:", g.vcount())
    print("Total edges:", g.ecount())