"""
analysis.py  —  turn output CSVs into the Part 2 / Part 3 results.
Owner: C (Matthew)

Use make_fake_csvs() on Day 1 to build and test everything before real data exists.
"""
import numpy as np
import pandas as pd
from scipy import stats
from src.interfaces import PACKETS_CSV_COLUMNS, NODE_STATS_CSV_COLUMNS
import warnings

# fake CSVs are no longer needed
"""
def make_fake_csvs(out_dir="output", n_reps=8, seed=0):
    #Fake data in the agreed format, so analysis code works before the engine does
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

"""

def ci95(values) -> tuple[float, float]:
    """Mean and half-width of 95% t-ConfidenceInterval across replications. TODO(C)."""

    alpha = 0.05 # because 1 - 0.95 == 0.05
    n = len(values)
    df = n-1
    crit_val = stats.t.ppf(1-alpha / 2, df)

    sample_mean = sum(values) / n
    sample_std_dev = np.std(values, ddof=1)

    standard_error = sample_std_dev / (n ** 0.5)

    half_width = crit_val * standard_error

    return (float(sample_mean),float( half_width))

def return_actual_interval(values):
    sample_mean, half_width = ci95(values)
    return (sample_mean - half_width, sample_mean + half_width)

def throughput(packets: pd.DataFrame, run_length: float, n_reps) -> pd.Series:
    """Completed packets per ms, one value per rep. TODO(C)."""
    lo_throughput = []
    # len(packets_rows) / run_length = throughput
    for rep_num in range(0, n_reps):
        #data["rep"].append(rep_num)
        #lo_packets_for_this_rep = packets.loc[packets['rep'] == rep_num, 'latency'].tolist()
        base_packets_df = packets.loc[packets['rep'] == rep_num]
        cur_run_throughput = len(base_packets_df)/run_length
        lo_throughput.append(cur_run_throughput)
        n = len(base_packets_df)

    return pd.Series(lo_throughput)
    

def latency_stats(packets: pd.DataFrame, n_reps) -> pd.DataFrame:
    """Per rep: mean latency and 99th percentile. TODO(C)."""
    data = {"rep": [],
            "mean": [],
            "99th_prcntl": []}
    for rep_num in range(0, n_reps):
        data["rep"].append(rep_num)
        #lo_packets_for_this_rep = packets.loc[packets['rep'] == rep_num, 'latency'].tolist()
        base_packets_df = packets.loc[packets['rep'] == rep_num, 'latency']
        
        #mean_latency = packets[packets['rep'] == rep_num]['latency'].mean()
        #print(f"mean_latency={mean_latency}")
        #raise NotImplementedError
        """
        n = (packets['rep']==0).sum()
        r = np.ceil(0.99 * (n - 1) + 1)
        if r > n - 1:
            raise ValueError("r is too big and this will cause a problem with indexing the 99th percentile")
        """
        mean_latency = base_packets_df.mean() #sum(lo_packets_for_this_rep) / len(lo_packets_for_this_rep)
        percentile_latency = base_packets_df.quantile(0.99)#np.percentile(lo_packets_for_this_rep, 0.99) #lo_packets_for_this_rep.quantile(0.99)
        data["mean"].append(mean_latency)
        data["99th_prcntl"].append(percentile_latency)
    latency_df = pd.DataFrame(data)
    return latency_df

def avg_node_util(node_stats: pd.DataFrame) -> pd.DataFrame:
    """per node utilization"""
    data = {'node': [],
            'avg_util': []}
    for node_num in range(1, 8):
        base_df = node_stats.loc[node_stats['node'] == node_num, 'utilization']#.tolist()
        cur_avg = base_df.mean() #sum(lo_util_for_this_node) / len(lo_util_for_this_node)
        data['node'].append(node_num)
        data['avg_util'].append(cur_avg)
    avg_df = pd.DataFrame(data)
    return avg_df

def node_metric_ci(node_stats: pd.DataFrame, column: str) -> pd.DataFrame:
    """Per node: mean and 95% CI of `column`, computed across replications."""
    rows = []
    for node, grp in node_stats.groupby("node"):
        lo, hi = return_actual_interval(grp[column].tolist())
        rows.append({"node": node, "mean": grp[column].mean(), "ci_low": lo, "ci_high": hi})
    return pd.DataFrame(rows)

def avg_queue_length_and_block_prob(node_stats: pd.DataFrame) -> pd.DataFrame:
    """this is only at node 3!!"""
    data = {"node": [3],
            "avg_lq": [],
            "avg_block_prob" : []}
    node_num = 3#for node_num in range(3, 4):

    base_lq_df = node_stats.loc[node_stats['node'] == node_num, 'Lq'] # .tolist()
    base_bp_df = node_stats.loc[node_stats['node'] == node_num, 'block_prob']#.tolist()
    cur_avg_lq = base_lq_df.mean()#sum(lo_lq_for_this_node) / len(lo_lq_for_this_node)
    cur_avg_bp = base_bp_df.mean()#sum(lo_block_prob_for_this_node) / len(lo_block_prob_for_this_node)
    #data["node"].append(node_num)
    data["avg_lq"].append(cur_avg_lq)
    data["avg_block_prob"].append(cur_avg_bp)
    avg_df = pd.DataFrame(data)
    return avg_df

def littles_law_table(node_stats):
    lambda_df = node_stats.copy()
    
    lambda_df["lambda*W"] = lambda_df["lambda"]*lambda_df["W"]
    return lambda_df.groupby("node")[["L", "lambda*W"]].mean()

def paired_t(design_a, design_b, alpha=0.05) -> dict:
    """
    CRN comparison. d_r = a_r - b_r per rep -> t-interval on mean difference.
    Negative mean_diff means A is lower (better, for latency) than B.
    """
    a = np.asarray(design_a, dtype=float)
    b = np.asarray(design_b, dtype=float)
    if a.shape != b.shape:
        raise ValueError("designs must have the same number of reps, aligned by rep")
    d = a - b
    mean_d, half = ci95(d.tolist())
    lo, hi = mean_d - half, mean_d + half
    t_stat, p_val = stats.ttest_rel(a, b)
    return {
        "mean_diff": mean_d,
        "half_width": half,
        "ci_low": lo,
        "ci_high": hi,
        "significant": not (lo <= 0 <= hi),   # CI excludes 0
        "t": float(t_stat),
        "p": float(p_val),
    }