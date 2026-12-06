# Link prediction on Italian Wikipedia: reproducing Table 3

Group 8: Luís Filipe Silva Forti (3981932) and Ariful Islam Riane (3981886)

This is our reproduction project for Graph Algorithms. We tried to reproduce Table 3 of the CS224W 2019 project
*Evolution and Link Prediction of the Wikipedia Network* (Zhang, Shi and He,
[pdf](https://snap.stanford.edu/class/cs224w-2019/project/26424675.pdf)).

Table 3 in that report compares three ways to predict which new links appear in Italian Wikipedia:

| Method | AUC in the report |
|---|---|
| Logistic regression (LR) | 0.730 |
| Temporal logistic regression (TLR) | 0.813 |
| GNN (SEAL with GraphSAGE) | 0.995 |

The authors' GitHub repo is offline now, so we wrote everything ourselves.

## What is in this folder

```
table3_reproduction.ipynb   runs all the steps and shows the results (start here)
src/
  config.py                 all settings: years, sample size, GNN settings
  data.py                   loads the snapshots into sparse matrices
  pairs.py                  picks the positive pairs (new links) and the negative pairs
  features.py               Jaccard, common neighbours, preferential attachment; LR and TLR
  gnn.py                    subgraph around a pair, distance labels, GraphSAGE model, training
  experiment.py             runs all methods for one seed
  checks.py                 checks for data leakage
  plots.py                  figures
requirements.txt            Python packages we used
results/                    tables and figures, written by the notebook
report/                     our written report (LaTeX)
dataset/                    the data (not included, see below)
```

## Install

We used Python 3.14 on Windows, on a laptop without a GPU. Everything runs on the CPU.

```bash
python -m venv .venv
.venv\Scripts\activate          # on Mac/Linux: source .venv/bin/activate
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
```

## Get the data

We use the Italian edition of WikiLinkGraphs (Consonni et al., 2019), from Zenodo:
https://zenodo.org/records/2539424

You need 8 yearly snapshots: 2010, 2011, 2012, 2013, 2015, 2016, 2017 and 2018. Together they are about 2.6 GB as `.gz`.

**Option 1, automatic (easiest):** do nothing. When you run the notebook, it creates the `dataset/` folder and downloads
any snapshot that is missing. This takes a few minutes, depending on your connection.

**Option 2, by hand:** the Zenodo page has files for 9 languages. Only take the Italian ones (names starting with `itwiki.`),
and only these 8:

```
itwiki.wikilink_graph.2010-03-01.csv.gz
itwiki.wikilink_graph.2011-03-01.csv.gz
itwiki.wikilink_graph.2012-03-01.csv.gz
itwiki.wikilink_graph.2013-03-01.csv.gz
itwiki.wikilink_graph.2015-03-01.csv.gz
itwiki.wikilink_graph.2016-03-01.csv.gz
itwiki.wikilink_graph.2017-03-01.csv.gz
itwiki.wikilink_graph.2018-03-01.csv.gz
```

Each one can also be downloaded directly, for example
https://zenodo.org/records/2539424/files/itwiki.wikilink_graph.2017-03-01.csv.gz?download=1 (change the year for the others).
Put them in a folder called `dataset` next to the notebook:

```
assignment2/
  table3_reproduction.ipynb
  dataset/
    itwiki.wikilink_graph.2010-03-01.csv.gz
    ...
```

Don't unzip the `.gz` files, pandas reads them as they are. An unzipped 2018 file also works if it is named `wikilink_graph.2018-03-01.csv`.
On the first run, each snapshot is parsed once and saved to `dataset/cache/`, so the next runs start faster.

The original report also used 2001 to 2009, but only for its evolution plots. Table 3 doesn't need them.

## Run

Open the notebook from this folder (so it can find `src/` and `dataset/`) and run all cells:

```bash
jupyter notebook table3_reproduction.ipynb
```

Or run it without opening it:

```bash
jupyter nbconvert --to notebook --execute --inplace table3_reproduction.ipynb --ExecutePreprocessor.timeout=-1
```

On our laptop (16 threads, 14 GB RAM) the full run takes about 25 minutes and uses about 5 GB of RAM.
Most of the time goes to the GNN: 3 seeds, plus one extra run for the hard-negative check.

The seeds are fixed (0, 1, 2), so you should get the same numbers we got. Very small differences can come from PyTorch on other hardware.
All settings are in `src/config.py`. If you are short on RAM or time, lower `N_PAIRS` or `EPOCHS` there.

## What the notebook does

1. **Loading the graph.** Loads the snapshots and checks them against the published numbers. 2018 has 2,117,022 articles and 37,814,105 links, which matches exactly.
2. **Pairs.** 10,000 new links (positives) and 10,000 random pairs without a link (negatives).
   Training uses links that are new in 2013, and testing uses links that are new in 2018. The training data is all from before 2014, like in the report.
   We only use articles that already exist in the year before. About 60% of new links come from brand-new articles,
   but those have no links yet, so there is nothing to predict them from.
3. **LR and TLR.** Computes Jaccard, common neighbours and preferential attachment for each pair, then trains LR (scores of year t) and TLR (scores of t, t-1 and t-2).
4. **GNN.** For each pair it takes the subgraph within 2 steps, labels the nodes by their distance to the pair, and trains 3 GraphSAGE layers with hidden size 12 and Adam.
5. **Table 3.** Runs all 3 seeds and puts our numbers next to the report's.
6. **Checks.** Looks for data leakage, and tests with harder negatives (pairs that are 2 steps apart).
7. **New articles.** Shows what would happen if links of brand-new articles were counted (not used for our results, because it needs future information).

## Our results (mean of 3 seeds)

| Method | Report | Ours |
|---|---|---|
| LR | 0.730 | 0.969 |
| TLR | 0.813 | 0.970 |
| GNN | 0.995 | 0.990 |

In short: the GNN gets close to the report. LR and TLR come out higher than in the report,
and we don't see the gain from the temporal features that the report found.
When we use harder negatives (pairs that are 2 steps apart), LR and TLR drop to about 0.76, but the GNN still gets 0.92.
The report explains the differences and our best guess why.

## Things to know

- `dataset/` and `.venv/` are not included, because they are too big.
- In the report, every year from 2014 on can be a test year, but the report doesn't say which one Table 3 uses.
  We test on 2018, the most recent year. So our runs don't use the 2014 snapshot.
