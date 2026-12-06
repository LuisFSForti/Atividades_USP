"""All settings of the project in one place."""
from pathlib import Path

# Folders, relative to the notebook
DATA_DIR = Path("dataset")
CACHE_DIR = DATA_DIR / "cache"
OUT_DIR = Path("results")
ZENODO = "https://zenodo.org/records/2539424/files"   # WikiLinkGraphs on Zenodo

# Time split. The report trains on snapshots before 2014 and tests on snapshots from 2014 on.
# A pair "at year t" gets its features from snapshot t, and its label says whether
# the link is new in snapshot t+1.
PIVOT_YEAR = 2014
TRAIN_LABEL_YEAR = 2013   # train on links new in 2013, features from 2012, 2011 and 2010
TEST_LABEL_YEAR = 2018    # test on links new in 2018, features from 2017, 2016 and 2015
TLR_LAGS = 3              # TLR uses the scores of t, t-1 and t-2

# All snapshots we need: the label year and the three years before it, for train and test
YEARS = sorted({y for t in (TRAIN_LABEL_YEAR, TEST_LABEL_YEAR) for y in range(t - TLR_LAGS, t + 1)})

N_PAIRS = 10_000          # positives per set, plus the same number of negatives (as in the report)
SEEDS = [0, 1, 2]

# GNN settings. The report only gives hidden size 12 and the Adam optimiser.
HOPS = 2                  # the subgraph holds everything within 2 steps of the two articles
MAX_NODES_PER_HOP = 100   # at most 100 new articles per step, because of hub articles
MAX_LABEL = 11            # distance labels above 11 share one slot of the one-hot vector
HIDDEN = 12               # from the report
LAYERS = 3                # number of GraphSAGE layers
DROPOUT = 0.5
LR_GNN = 1e-3             # Adam learning rate (the PyTorch default)
BATCH_SIZE = 128
EPOCHS = 30               # maximum; training stops earlier if validation AUC stops improving
PATIENCE = 5              # stop after 5 epochs without improvement
VAL_FRACTION = 0.1        # 10% of the training pairs are used for early stopping

# The numbers we compare with: Table 3 of the report (itwiki column)
PAPER_T3 = {"LR": 0.730, "TLR": 0.813, "GNN": 0.995}
