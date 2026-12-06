"""The GNN: SEAL-style subgraphs around each pair, classified by a GraphSAGE network.

Idea (SEAL, Zhang and Chen 2018): to decide whether x and y will get linked, cut out
the small graph around x and y, label every node by its distance to x and to y,
and let a GNN classify that small graph as "link next year" or "no link".
"""
import numpy as np
import pandas as pd
import scipy.sparse as sp
import torch
import torch.nn as nn
import torch.nn.functional as F
from scipy.sparse.csgraph import shortest_path
from sklearn.metrics import roc_auc_score
from torch_geometric.data import Data
from torch_geometric.loader import DataLoader
from torch_geometric.nn import SAGEConv, global_mean_pool

from .config import (HOPS, MAX_NODES_PER_HOP, MAX_LABEL, HIDDEN, LAYERS, DROPOUT,
                     LR_GNN, BATCH_SIZE, EPOCHS, PATIENCE, VAL_FRACTION)


class SubgraphExtractor:
    """Cuts out the subgraph around a pair (x, y) in one snapshot S.

    In the subgraph, x is always node 0 and y is always node 1.
    """
    EXACT_LIMIT = 20_000   # if a step has more neighbours than this to list, we sample instead
    HUB_DEGREE = 2_000     # articles with more neighbours than this are treated as hubs

    def __init__(self, S):
        # U.indices[U.indptr[a] : U.indptr[a+1]] is the sorted list of neighbours of article a
        self.indptr, self.indices, self.deg = S.U.indptr, S.U.indices, S.deg
        # pos[page id] = position of that article in the current subgraph, or -1 if not in it
        self.pos = np.full(S.U.shape[0], -1, dtype=np.int64)
        self.log_in = np.log1p(S.in_deg).astype(np.float32)
        self.log_out = np.log1p(S.out_deg).astype(np.float32)

    def neighbours(self, a):
        return self.indices[self.indptr[a]:self.indptr[a + 1]]

    def collect_nodes(self, x, y, rng):
        """Step out from x and y, HOPS times, adding at most MAX_NODES_PER_HOP new articles per step."""
        nodes = [np.array([x, y], dtype=np.int64)]
        self.pos[x], self.pos[y] = 0, 1
        count, fringe = 2, nodes[0]          # fringe = the articles added in the last step
        for _ in range(HOPS):
            degs = self.deg[fringe].astype(float)
            total = degs.sum()
            if total == 0:
                break
            if total <= self.EXACT_LIMIT:
                # small enough: list all neighbours of the fringe
                cand = np.unique(np.concatenate([self.neighbours(a) for a in fringe]))
            else:
                # too many (a hub is in the fringe): pick 400 random links out of the fringe.
                # A fringe article with more neighbours is picked more often.
                k = 4 * MAX_NODES_PER_HOP
                src = rng.choice(fringe, size=k, p=degs / total)
                offset = (rng.random(k) * self.deg[src]).astype(np.int64)
                cand = np.unique(self.indices[self.indptr[src] + offset])
            cand = cand[self.pos[cand] < 0].astype(np.int64)      # only articles not in the subgraph yet
            if len(cand) > MAX_NODES_PER_HOP:
                cand = rng.choice(cand, MAX_NODES_PER_HOP, replace=False)
            if len(cand) == 0:
                break
            self.pos[cand] = np.arange(count, count + len(cand))
            count += len(cand)
            nodes.append(cand)
            fringe = cand
        return np.concatenate(nodes)

    def collect_edges(self, nodes):
        """All links between the articles of the subgraph, in both directions (2 x E array).

        Reading the neighbour list of a hub (100,000+ entries) for every subgraph would be
        slow. So we read the lists of the normal articles only. That already finds every
        link that touches at least one normal article. The few links between two hubs are
        found with a binary search in the hubs' sorted neighbour lists.
        """
        hub = self.deg[nodes] > self.HUB_DEGREE
        lo, hi = np.flatnonzero(~hub), np.flatnonzero(hub)
        parts = []
        if len(lo):
            rows = [self.neighbours(nodes[i]) for i in lo]
            s = np.repeat(lo, [len(r) for r in rows])    # local index of the article the link starts from
            d = self.pos[np.concatenate(rows)]           # local index of the neighbour, -1 if outside
            s, d = s[d >= 0], d[d >= 0]
            parts.append(np.vstack([s, d]))
            parts.append(np.vstack([d[hub[d]], s[hub[d]]]))   # the hub -> normal direction
        if len(hi) > 1:
            for i in hi:
                row = self.neighbours(nodes[i])
                others = hi[hi != i]
                j = np.searchsorted(row, nodes[others])
                found = (j < len(row)) & (row[np.minimum(j, len(row) - 1)] == nodes[others])
                parts.append(np.vstack([np.full(found.sum(), i), others[found]]))
        return np.hstack(parts) if parts else np.zeros((2, 0), dtype=np.int64)

    @staticmethod
    def drnl(edges, n):
        """Double-radius node labels (Eq. 6 of the report).

        dx = distance to x with y removed, dy = distance to y with x removed, d = dx + dy.
        label = 1 + min(dx, dy) + (d//2) * (d//2 + d%2 - 1)
        x and y get label 1. Nodes that cannot reach x or y get label 0.
        """
        adj = sp.csr_matrix((np.ones(edges.shape[1]), (edges[0], edges[1])), shape=(n, n))
        dx, dy = np.full(n, np.inf), np.full(n, np.inf)
        keep = np.r_[0, np.arange(2, n)]          # all nodes except y (node 1)
        dx[keep] = shortest_path(adj[keep][:, keep], directed=False, unweighted=True, indices=0)
        keep = np.r_[1, np.arange(2, n)]          # all nodes except x (node 0)
        dy[keep] = shortest_path(adj[keep][:, keep], directed=False, unweighted=True, indices=0)
        d = dx + dy
        ok = np.isfinite(d)
        di = d[ok].astype(np.int64)
        labels = np.zeros(n, dtype=np.int64)
        labels[ok] = 1 + np.minimum(dx[ok], dy[ok]).astype(np.int64) + (di // 2) * (di // 2 + di % 2 - 1)
        labels[0] = labels[1] = 1
        return labels

    def subgraph(self, x, y, label, cn, rng):
        """The subgraph of pair (x, y) as a PyTorch Geometric Data object.

        Node features (15): one-hot distance label (12), log in-degree, log out-degree,
        and log(1 + common neighbours of x and y), the same value for every node.
        """
        nodes = self.collect_nodes(x, y, rng)
        edges = self.collect_edges(nodes)
        self.pos[nodes] = -1                      # reset for the next pair
        n = len(nodes)
        labels = np.minimum(self.drnl(edges, n), MAX_LABEL)
        feats = np.zeros((n, MAX_LABEL + 4), dtype=np.float32)
        feats[np.arange(n), labels] = 1
        feats[:, -3] = self.log_in[nodes]
        feats[:, -2] = self.log_out[nodes]
        feats[:, -1] = np.log1p(cn)
        return Data(x=torch.from_numpy(feats), edge_index=torch.from_numpy(edges.astype(np.int64)),
                    y=torch.tensor([float(label)]))


def build_graphs(S, pairs, y, cn, rng):
    """One subgraph per pair, all from snapshot S. cn = common neighbours of each pair."""
    ex = SubgraphExtractor(S)
    return [ex.subgraph(int(a), int(b), int(l), c, rng) for (a, b), l, c in zip(pairs, y, cn)]


class SEALSage(nn.Module):
    """3 GraphSAGE layers, then one vector per subgraph, then a small classifier.

    The vector of a subgraph = [mean over all its nodes, node x, node y].
    """

    def __init__(self, in_dim, hidden=HIDDEN, layers=LAYERS, dropout=DROPOUT):
        super().__init__()
        dims = [in_dim] + [hidden] * layers
        self.convs = nn.ModuleList(SAGEConv(a, b) for a, b in zip(dims[:-1], dims[1:]))
        self.lin1 = nn.Linear(3 * hidden, hidden)
        self.lin2 = nn.Linear(hidden, 1)
        self.dropout = dropout

    def forward(self, data):
        h = data.x
        for conv in self.convs:
            # each node mixes its own features with the mean of its neighbours' features
            h = F.relu(conv(h, data.edge_index))
        # In a batch, the subgraphs are stacked; data.ptr says where each one starts.
        # So data.ptr[:-1] are the x nodes and data.ptr[:-1] + 1 the y nodes.
        first = data.ptr[:-1]
        g = torch.cat([global_mean_pool(h, data.batch), h[first], h[first + 1]], dim=1)
        g = F.dropout(F.relu(self.lin1(g)), p=self.dropout, training=self.training)
        return self.lin2(g).squeeze(-1)           # one number per subgraph (before the sigmoid)


@torch.no_grad()
def predict(model, graphs):
    """Probability of a link for each subgraph."""
    model.eval()
    return torch.cat([torch.sigmoid(model(b)) for b in DataLoader(graphs, batch_size=512)]).numpy()


def train_gnn(train_graphs, seed):
    """Trains the GNN with Adam. 10% of the training graphs are kept apart for early stopping.

    Returns the model of the epoch with the best validation AUC, and the history per epoch.
    The test graphs are never used here.
    """
    torch.manual_seed(seed)
    idx = np.random.default_rng(seed).permutation(len(train_graphs))
    n_val = int(VAL_FRACTION * len(idx))
    val = [train_graphs[i] for i in idx[:n_val]]
    fit = [train_graphs[i] for i in idx[n_val:]]
    y_val = np.array([float(g.y) for g in val])

    model = SEALSage(train_graphs[0].x.shape[1])
    opt = torch.optim.Adam(model.parameters(), lr=LR_GNN)
    loader = DataLoader(fit, batch_size=BATCH_SIZE, shuffle=True)
    best_auc, best_state, bad, history = -1, None, 0, []
    for epoch in range(1, EPOCHS + 1):
        model.train()
        total = 0
        for batch in loader:
            opt.zero_grad()
            loss = F.binary_cross_entropy_with_logits(model(batch), batch.y)
            loss.backward()
            opt.step()
            total += loss.item() * batch.num_graphs
        val_auc = roc_auc_score(y_val, predict(model, val))
        history.append((epoch, total / len(fit), val_auc))
        if val_auc > best_auc:                    # remember the best model so far
            best_auc, bad = val_auc, 0
            best_state = {k: v.clone() for k, v in model.state_dict().items()}
        else:
            bad += 1
            if bad >= PATIENCE:
                break
    model.load_state_dict(best_state)
    return model, pd.DataFrame(history, columns=["epoch", "train loss", "val AUC"])
