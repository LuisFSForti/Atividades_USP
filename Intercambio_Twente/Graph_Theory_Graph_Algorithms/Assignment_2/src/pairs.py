"""Choosing the positive pairs (new links) and the negative pairs (no link)."""
import numpy as np


def new_links(prev, nxt):
    """All links u -> v that are in snapshot `nxt` but not in snapshot `prev`.

    Also returns, for each new link, whether both articles already existed in `prev`.
    """
    D = (nxt.A - prev.A).tocoo()          # +1 where a link was added, -1 where it was removed
    added = D.data == 1
    u, v = D.row[added].astype(np.int64), D.col[added].astype(np.int64)
    return u, v, prev.active[u] & prev.active[v]


def has_link(A, u, v):
    """For arrays u and v: True where the link u[i] -> v[i] exists in A."""
    return np.asarray(A[u, v]).ravel() > 0


def sample_pairs(prev, nxt, pool, n, rng, existing_only=True):
    """n positives and n negatives, shuffled. Label 1 = new link in `nxt`, 0 = no link.

    pool           the candidate positives (from new_links)
    existing_only  if True, negatives are drawn from articles that exist in `prev`;
                   if False, from articles that exist in `nxt`. False needs knowledge
                   of the next year, and we only use it in the leakage check.
    """
    pu, pv = pool
    i = rng.choice(len(pu), size=n, replace=False)
    pos = np.column_stack([pu[i], pv[i]])

    # Negatives: random pairs u != v with no link u -> v in either year.
    # We draw more candidates than needed and drop the ones that do have a link.
    nodes = np.flatnonzero(prev.active if existing_only else nxt.active)
    neg, found = [], 0
    while found < n:
        u, v = rng.choice(nodes, 2 * n), rng.choice(nodes, 2 * n)
        ok = u != v
        u, v = u[ok], v[ok]
        ok = ~has_link(prev.A, u, v) & ~has_link(nxt.A, u, v)
        neg.append(np.column_stack([u[ok], v[ok]]))
        found += ok.sum()
    neg = np.unique(np.vstack(neg), axis=0)          # remove duplicates
    neg = neg[rng.permutation(len(neg))[:n]]

    pairs = np.vstack([pos, neg]).astype(np.int64)
    y = np.r_[np.ones(n), np.zeros(n)].astype(np.int8)
    order = rng.permutation(2 * n)
    return pairs[order], y[order]


def sample_hard_pairs(prev, nxt, pool, n, rng):
    """Like sample_pairs, but the negatives are 2 steps apart instead of random.

    We walk u -> w -> v over random neighbours, and keep (u, v) if there is no link
    between u and v (in either direction) and no link u -> v appears next year.
    These pairs share at least one neighbour, so they are much harder to tell apart
    from real new links.
    """
    pu, pv = pool
    i = rng.choice(len(pu), size=n, replace=False)
    pos = np.column_stack([pu[i], pv[i]])

    U = prev.U
    nodes = np.flatnonzero(prev.active)
    neg, found = [], 0
    while found < n:
        u = rng.choice(nodes, 2 * n)
        # a random neighbour of u: U.indices[U.indptr[u] : U.indptr[u+1]] are u's neighbours
        w = U.indices[U.indptr[u] + (rng.random(2 * n) * prev.deg[u]).astype(np.int64)]
        v = U.indices[U.indptr[w] + (rng.random(2 * n) * prev.deg[w]).astype(np.int64)]
        ok = u != v
        u, v = u[ok], v[ok]
        ok = ~has_link(prev.A, u, v) & ~has_link(prev.A, v, u) & ~has_link(nxt.A, u, v)
        neg.append(np.column_stack([u[ok], v[ok]]))
        found += ok.sum()
    neg = np.unique(np.vstack(neg), axis=0)
    neg = neg[rng.permutation(len(neg))[:n]]

    pairs = np.vstack([pos, neg]).astype(np.int64)
    y = np.r_[np.ones(n), np.zeros(n)].astype(np.int8)
    order = rng.permutation(2 * n)
    return pairs[order], y[order]
