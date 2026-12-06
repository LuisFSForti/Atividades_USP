"""Running all methods on one set of training and test pairs."""
import time

import numpy as np
from sklearn.metrics import roc_auc_score

from .config import TRAIN_LABEL_YEAR, TEST_LABEL_YEAR, N_PAIRS
from .pairs import sample_pairs
from .features import temporal_scores, lr_inputs, fit_logreg
from .gnn import build_graphs, train_gnn, predict


def evaluate(snaps, tr_pairs, tr_y, te_pairs, te_y, rng, seed):
    """Trains LR, TLR and the GNN on the training pairs and returns their test AUC.

    The three single scores (JC, CN, PA) are also returned. They need no training,
    the score itself is the prediction.
    """
    tr_scores = temporal_scores(snaps, tr_pairs, TRAIN_LABEL_YEAR)
    te_scores = temporal_scores(snaps, te_pairs, TEST_LABEL_YEAR)
    row = {}
    for j, name in enumerate(["JC", "CN", "PA"]):
        row[name] = roc_auc_score(te_y, te_scores[:, j])

    lr = fit_logreg(lr_inputs(tr_scores[:, :3]), tr_y, seed)            # year t only
    row["LR"] = roc_auc_score(te_y, lr.predict_proba(lr_inputs(te_scores[:, :3]))[:, 1])
    tlr = fit_logreg(lr_inputs(tr_scores), tr_y, seed)                   # years t, t-1, t-2
    row["TLR"] = roc_auc_score(te_y, tlr.predict_proba(lr_inputs(te_scores))[:, 1])

    # subgraphs come from the feature year: 2012 for training, 2017 for testing
    tr_graphs = build_graphs(snaps[TRAIN_LABEL_YEAR - 1], tr_pairs, tr_y, tr_scores[:, 1], rng)
    te_graphs = build_graphs(snaps[TEST_LABEL_YEAR - 1], te_pairs, te_y, te_scores[:, 1], rng)
    model, history = train_gnn(tr_graphs, seed)
    row["GNN"] = roc_auc_score(te_y, predict(model, te_graphs))
    return row, history


def run_seed(snaps, pools, seed):
    """Samples new training and test pairs with this seed, then runs evaluate()."""
    start = time.time()
    rng = np.random.default_rng(seed)
    tr_pairs, tr_y = sample_pairs(snaps[TRAIN_LABEL_YEAR - 1], snaps[TRAIN_LABEL_YEAR],
                                  pools[TRAIN_LABEL_YEAR], N_PAIRS, rng)
    te_pairs, te_y = sample_pairs(snaps[TEST_LABEL_YEAR - 1], snaps[TEST_LABEL_YEAR],
                                  pools[TEST_LABEL_YEAR], N_PAIRS, rng)
    row, history = evaluate(snaps, tr_pairs, tr_y, te_pairs, te_y, rng, seed)
    print(f"seed {seed}: LR {row['LR']:.3f}  TLR {row['TLR']:.3f}  GNN {row['GNN']:.3f}"
          f"  ({len(history)} epochs, {time.time() - start:.0f}s)")
    return row, history
