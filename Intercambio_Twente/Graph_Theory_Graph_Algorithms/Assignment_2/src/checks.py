"""Checks for data leakage, and the analysis of links that involve new articles."""
import numpy as np
from sklearn.metrics import roc_auc_score

from .config import TRAIN_LABEL_YEAR, TEST_LABEL_YEAR, N_PAIRS
from .pairs import sample_pairs, has_link
from .features import pair_scores, temporal_scores, lr_inputs, fit_logreg
from .gnn import SubgraphExtractor


def construction_checks(snaps, pools, seed=0):
    """Checks that the pairs are built without leaking the answer.

    - no positive pair is already linked in the feature year,
    - no test pair also appears in the training pairs,
    - a subgraph only contains an x-y edge when the reverse link y -> x already exists,
    - how far apart positives and negatives are (the "shortcut" that makes the task easy).
    """
    rng = np.random.default_rng(seed)
    tr_pairs, tr_y = sample_pairs(snaps[TRAIN_LABEL_YEAR - 1], snaps[TRAIN_LABEL_YEAR],
                                  pools[TRAIN_LABEL_YEAR], N_PAIRS, rng)
    te_pairs, te_y = sample_pairs(snaps[TEST_LABEL_YEAR - 1], snaps[TEST_LABEL_YEAR],
                                  pools[TEST_LABEL_YEAR], N_PAIRS, rng)
    S = snaps[TEST_LABEL_YEAR - 1]
    u, v = te_pairs[:, 0], te_pairs[:, 1]
    pos = te_y == 1

    # build the subgraphs of the first 2000 test pairs and count the ones with an x-y edge
    ex = SubgraphExtractor(S)
    xy_edge = []
    for a, b in te_pairs[:2000]:
        nodes = ex.collect_nodes(a, b, rng)
        edges = ex.collect_edges(nodes)
        ex.pos[nodes] = -1
        xy_edge.append(((edges[0] == 0) & (edges[1] == 1)).any())

    # "within 2 steps" = they share a neighbour, or v already links back to u
    close = (pair_scores(S, te_pairs)[:, 1] > 0) | has_link(S.A, v, u)
    train_set = set(map(tuple, tr_pairs))
    return {
        "positives already linked in the feature year": int(has_link(S.A, u[pos], v[pos]).sum()),
        "test pairs that also occur in training": sum(tuple(p) in train_set for p in te_pairs),
        "subgraphs with an x-y edge (first 2,000 pairs)": int(np.sum(xy_edge)),
        "pairs with a reverse link y->x (first 2,000 pairs)": int(has_link(S.A, v[:2000], u[:2000]).sum()),
        "positives within 2 steps": f"{close[pos].mean():.1%}",
        "negatives within 2 steps": f"{close[~pos].mean():.1%}",
        "AUC of 'within 2 steps' alone": round(roc_auc_score(te_y, close), 3),
    }


def new_article_check(snaps, all_pools, seed=0):
    """What happens if we also count new links of articles that did not exist yet?

    This needs to know which articles will exist next year, so it uses future
    information. We do NOT use it for our results; it only shows how LR and TLR would
    change. The GNN is skipped here.
    """
    rng = np.random.default_rng(seed)
    tr_pairs, tr_y = sample_pairs(snaps[TRAIN_LABEL_YEAR - 1], snaps[TRAIN_LABEL_YEAR],
                                  all_pools[TRAIN_LABEL_YEAR], N_PAIRS, rng, existing_only=False)
    te_pairs, te_y = sample_pairs(snaps[TEST_LABEL_YEAR - 1], snaps[TEST_LABEL_YEAR],
                                  all_pools[TEST_LABEL_YEAR], N_PAIRS, rng, existing_only=False)
    tr_scores = temporal_scores(snaps, tr_pairs, TRAIN_LABEL_YEAR)
    te_scores = temporal_scores(snaps, te_pairs, TEST_LABEL_YEAR)
    S = snaps[TEST_LABEL_YEAR - 1]
    new_article = ~S.active[te_pairs[:, 0]] | ~S.active[te_pairs[:, 1]]
    pos = te_y == 1

    row = {}
    lr = fit_logreg(lr_inputs(tr_scores[:, :3]), tr_y, seed)
    row["LR"] = roc_auc_score(te_y, lr.predict_proba(lr_inputs(te_scores[:, :3]))[:, 1])
    tlr = fit_logreg(lr_inputs(tr_scores), tr_y, seed)
    row["TLR"] = roc_auc_score(te_y, tlr.predict_proba(lr_inputs(te_scores))[:, 1])
    row["'new article' alone"] = roc_auc_score(te_y, new_article)
    shares = {"positives with a new article": new_article[pos].mean(),
              "negatives with a new article": new_article[~pos].mean()}
    return row, shares
