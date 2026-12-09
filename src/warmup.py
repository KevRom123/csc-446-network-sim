"""
warmup.py  —  Welch's method to pick the warm-up period.
Owner: B (Kevin)

Steps:
  1. Run R pilot reps from EMPTY, record latency over time.
  2. Average across reps -> one curve.
  3. Smooth it with a moving average (window = about one arrival wave).
  4. Warm-up = where the smoothed curve goes flat.
Put the chosen value into config.WARMUP.
Method: Welch's procedure (Law & Kelton, Simulation Modeling and Analysis).
"""
import numpy as np
from src import config
from src.engine import run_replication

BIN = 500.0

def pilot_runs(R=10, length=80_000.0, seed0=9000):
    m = int(length // BIN)
    Y = np.full((R, m), np.nan)
    for r in range(R):
        pk, _ = run_replication(r, seed0 + r, warmup=0.0, run_length=length)
        exit_t = np.array([p[3] for p in pk])
        lat = np.array([p[4] for p in pk])
        slot = (exit_t // BIN).astype(int)
        for i in range(m):
            here = lat[slot == i]
            if len(here):
                Y[r, i] = here.mean()
    return Y

def welch(Y, w):
    avg = np.nanmean(Y, axis=0)
    m = len(avg)
    smooth = []
    for i in range(m - w):
        if i < w:
            smooth.append(avg[: 2 * i + 1].mean())
        else:
            smooth.append(avg[i - w : i + w + 1].mean())
    return avg, np.array(smooth)



def plot_welch(avg, smooth, w, out_path="output/welch.png", cutoff_ms=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    t_avg = np.arange(len(avg)) * BIN / 1000
    t_smooth = np.arange(len(smooth)) * BIN / 1000
    plt.figure(figsize=(9, 4))
    plt.plot(t_avg, avg, alpha=0.3, label="average of runs")
    plt.plot(t_smooth, smooth, lw=2, label=f"smoothed (w = {w} slots)")
    if cutoff_ms is not None:
        plt.axvline(cutoff_ms / 1000, ls="--", color="k", label="warm-up cutoff")
    plt.xlabel("time (s)")
    plt.ylabel("mean latency (ms)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_path, dpi=120)
    plt.close()
    print(f"saved {out_path}")

if __name__ == "__main__":
    import sys
    w = int(config.NHPP_PERIOD / BIN / 2)
    print(f"running pilot reps (w = {w} slots)...")
    Y = pilot_runs()
    avg, smooth = welch(Y, w)
    cutoff = float(sys.argv[1]) * 1000 if len(sys.argv) > 1 else None
    plot_welch(avg, smooth, w, cutoff_ms=cutoff)
    for i in range(0, len(smooth), 5):
        print(f"{i * BIN / 1000:5.1f} s   {smooth[i]:6.2f} ms")