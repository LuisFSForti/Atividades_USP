# Assignment 3 - group 8

Luis Filipe Silva Forti (s3981932), Ariful Islam Riane (s3981886)

## Files

- `main.ipynb` - the notebook that runs everything: loads the graph, plots the degree distribution,
  runs HITS and PageRank, prints the top 10 pages and makes the graph drawings. It is saved with its
  outputs.
- `src/algorithms.py` - our own code for loading the graph (adjacency lists and degrees), PageRank,
  HITS, getting the top k pages and the X-hop neighborhood used for the drawings.
- `src/plots.py` - the degree distribution plot and the graph visualizations.
- `results/` - the figures made by the notebook.
- `requirements.txt` - python packages we used.

## Running it

1. Use Python 3.12 or newer (the notebook uses f-strings with nested quotes, which older versions
   don't accept).
2. Download `web-Google.txt.gz` from https://snap.stanford.edu/data/web-Google.html, unzip it and put
   `web-Google.txt` in this folder, next to `main.ipynb`.
3. `pip install -r requirements.txt`
4. Open `main.ipynb` and run the cells in order.

Run times on our laptop: PageRank about 3 minutes (89 iterations), HITS about 20 minutes (285
iterations). The visualization cell takes around 3 hours because of the layouts for the 2-hop
neighborhood and the full graph; its figures are already in `results/`, so it can be skipped.

PageRank and HITS are written from scratch with plain Python lists. igraph and matplotlib are only
used for drawing, and tqdm only shows the progress bars.
