"""
analysis.py  —  turn output CSVs into the Part 2 / Part 3 results.
Owner: C

Use make_fake_csvs() on Day 1 to build and test everything before real data exists.
"""
import numpy as np
import pandas as pd
from scipy import stats
from src.interfaces import PACKETS_CSV_COLUMNS, NODE_STATS_CSV_COLUMNS


def make_fake_csvs(out_dir="output", n_reps=8, seed=0):
    """Fake data in the agreed format, so analysis code works before the engine does."""
    g = np.random.default_rng(seed)
    pk, ns = [], []
    for r in range(n_reps):
        for i in range(2000):
            t0 = g.uniform(0, 48_000)
            lat = g.gamma(3, 8)
            pk.append([r, i, t0, t0 + lat, lat, "1-2-3-4-7"])
        for n in range(1, 8):
            lam = 0.5 * g.uniform(0.9, 1.1)
            W = g.uniform(2, 20)
            ns.append([r, n, int(lam * 48_000), int(lam * 48_000), lam,
                       lam * W, lam * W * 0.4, W, g.uniform(0.3, 0.9),
                       0.0, 0.05 if n == 3 else 0.0])
    pd.DataFrame(pk, columns=PACKETS_CSV_COLUMNS).to_csv(f"{out_dir}/packets.csv", index=False)
    pd.DataFrame(ns, columns=NODE_STATS_CSV_COLUMNS).to_csv(f"{out_dir}/node_stats.csv", index=False)


def ci95(values) -> tuple[float, float]:
    """Mean and half-width of 95% t-CI across replications. TODO(C)."""
    raise NotImplementedError


def throughput(packets: pd.DataFrame, run_length: float) -> pd.Series:
    """Completed packets per ms, one value per rep. TODO(C)."""
    raise NotImplementedError


def latency_stats(packets: pd.DataFrame) -> pd.DataFrame:
    """Per rep: mean latency and 99th percentile. TODO(C)."""
    raise NotImplementedError


def littles_law_table(node_stats: pd.DataFrame) -> pd.DataFrame:
    """Per node: L vs lambda*W, with CIs. TODO(C). Discuss Node 2 in the report."""
    raise NotImplementedError


def paired_t(design_a, design_b) -> dict:
    """
    CRN comparison of two designs (same seeds per rep).
    Differences d_r = a_r - b_r -> CI on mean difference.
    If CI excludes 0 -> designs differ. TODO(C).
    """
    raise NotImplementedError
