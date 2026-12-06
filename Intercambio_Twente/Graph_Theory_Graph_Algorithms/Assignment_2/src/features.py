"""The three pair scores (JC, CN, PA) and the two logistic regressions (LR and TLR)."""
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .config import TLR_LAGS


def pair_scores(S, pairs):
    """Jaccard, common neighbours and preferential attachment for each pair, in snapshot S.

    Returns an array with 3 columns: JC, CN, PA.
    An article that does not exist in S has no neighbours, so all its scores are 0.
    """
    u, v = pairs[:, 0], pairs[:, 1]
    # Row u of U marks the neighbours of u. Multiplying row u and row v element by element
    # keeps only the neighbours they share, so the row sum is the number of common neighbours.
    cn = np.asarray(S.U[u].multiply(S.U[v]).sum(axis=1)).ravel().astype(float)
    du, dv = S.deg[u].astype(float), S.deg[v].astype(float)
    union = du + dv - cn                                    # |Γ(u) ∪ Γ(v)|
    jc = np.divide(cn, union, out=np.zeros_like(cn), where=union > 0)
    return np.column_stack([jc, cn, du * dv])


def temporal_scores(snaps, pairs, label_year):
    """The 3 scores for years t, t-1 and t-2 (t = label_year - 1), side by side: 9 columns.

    LR uses the first 3 columns (year t), TLR uses all 9.
    """
    t = label_year - 1
    return np.hstack([pair_scores(snaps[t - k], pairs) for k in range(TLR_LAGS)])


def lr_inputs(scores):
    """CN and PA can be huge (PA goes up to 10^10), so we take log(1 + x) of them."""
    X = scores.copy()
    X[:, 1::3] = np.log1p(X[:, 1::3])    # CN columns
    X[:, 2::3] = np.log1p(X[:, 2::3])    # PA columns
    return X


def fit_logreg(X, y, seed):
    """Logistic regression, after scaling each feature to mean 0 and standard deviation 1."""
    model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, random_state=seed))
    return model.fit(X, y)
