"""Loading the WikiLinkGraphs snapshots and turning them into sparse matrices."""
import urllib.request

import numpy as np
import pandas as pd
import scipy.sparse as sp

from .config import DATA_DIR, CACHE_DIR, ZENODO


def snapshot_file(year):
    """Path of the snapshot of one year. Downloads it from Zenodo if it is not in dataset/ yet."""
    for name in [f"wikilink_graph.{year}-03-01.csv", f"itwiki.wikilink_graph.{year}-03-01.csv.gz"]:
        if (DATA_DIR / name).exists():
            return DATA_DIR / name
    path = DATA_DIR / f"itwiki.wikilink_graph.{year}-03-01.csv.gz"
    print("downloading", path.name)
    urllib.request.urlretrieve(f"{ZENODO}/{path.name}?download=1", path)
    return path


def load_edges(year):
    """Returns two arrays (source page id, target page id), one entry per link.

    Reading the CSV takes a few seconds, so the result is saved in dataset/cache
    and read from there next time.
    """
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache = CACHE_DIR / f"itwiki_{year}.npz"
    if cache.exists():
        z = np.load(cache)
        return z["src"], z["dst"]
    # The file is tab-separated: page_id_from, page_title_from, page_id_to, page_title_to.
    # We only need the ids. quoting=3 means "ignore quotes", because some titles contain them.
    df = pd.read_csv(snapshot_file(year), sep="\t", usecols=["page_id_from", "page_id_to"],
                     dtype=np.int32, quoting=3)
    src, dst = df["page_id_from"].to_numpy(), df["page_id_to"].to_numpy()
    np.savez(cache, src=src, dst=dst)
    return src, dst


class Snapshot:
    """The link graph of one year.

    We use page ids directly as node numbers, so every snapshot has the same size n
    and the same article has the same row in every year.
      A        directed adjacency matrix: A[u, v] = 1 if article u links to article v
      U        undirected version (A + A transposed): the neighbours of u, in-links and out-links
      deg      number of neighbours |Γ(u)|
      active   True for articles that have at least one link in this snapshot
    """

    def __init__(self, year, src, dst, n):
        self.year = year
        self.n_rows = len(src)                      # number of lines in the file
        keep = src != dst                           # remove links from a page to itself
        A = sp.csr_matrix((np.ones(keep.sum(), dtype=np.int8), (src[keep], dst[keep])), shape=(n, n))
        A.sum_duplicates()
        A.data[:] = 1                               # a link that appears twice still counts once
        U = (A + A.T).tocsr()
        U.data[:] = 1
        U.sort_indices()                            # sorted neighbour lists, needed for binary search later
        self.A, self.U = A, U
        self.out_deg = np.diff(A.indptr)            # links going out of each article
        self.in_deg = np.bincount(A.indices, minlength=n)   # links coming in
        self.deg = np.diff(U.indptr)
        self.active = self.deg > 0
        self.n_nodes = int(self.active.sum())
        self.n_edges = int(A.nnz)


def load_snapshots(years):
    """Loads all the given years and returns a dict {year: Snapshot}."""
    raw = {y: load_edges(y) for y in years}
    n = int(max(max(s.max(), d.max()) for s, d in raw.values())) + 1   # largest page id + 1
    return {y: Snapshot(y, *raw[y], n) for y in years}


def overview(snaps):
    """Table with the number of nodes, links and the average degree of each snapshot."""
    return pd.DataFrame([{
        "year": y, "nodes": s.n_nodes, "edge rows": s.n_rows, "distinct links": s.n_edges,
        "avg degree (in+out)": round(2 * s.n_edges / s.n_nodes, 2),
    } for y, s in snaps.items()]).set_index("year")
