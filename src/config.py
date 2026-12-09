"""
config.py  —  SHARED. All model parameters live here.
Owner: ALL (change only after telling the group)

Time unit everywhere: MILLISECONDS (ms).
"""

# ---------------- Run settings ----------------
N_REPS = 8                 # independent replications
RUN_LENGTH = 48_000.0      # ms of data AFTER warm-up (48 s)
WARMUP = 15_000.0          # ms, from Welch's method (see output/welch.png)
BASE_SEED = 446            # rep r uses seeds derived from BASE_SEED + r

# ---------------- Arrivals (Node 1, NHPP) ----------------
# DECIDE ON DAY 1. Keep peak rate < 0.75 pkt/ms (Node 1 max = 3 servers / 4 ms).
NHPP_BASE_RATE = 0.40      # pkt/ms, off-peak
NHPP_PEAK_RATE = 0.65      # pkt/ms, peak
NHPP_PERIOD = 24_000.0     # ms, one wave; 48 s window = exactly 2 waves
# ---------------- Nodes ----------------
# Node ids: 1 Ingress, 2 DPI, 3 Load Balancer, 4 Cluster A, 5 Cluster B,
#           6 Quarantine, 7 Database, 8 Sink
SERVERS = {1: 3, 2: 2, 3: 4, 4: 5, 5: 3, 6: 1, 7: 4}

NODE3_CAPACITY_K = 15      # ASSUMPTION: K = total packets at Node 3 (queue + in service)

# Service-time parameters (all ms). Assumptions noted -> put them in the report.
SERVICE = {
    1: {"dist": "lognormal",   "mean": 4.0, "sd": 1.2},        # ASSUMPTION: given as real mean/sd, not log-scale
    2: {"dist": "exponential", "rate": 0.5},                   # 0.5 pkt/ms -> mean 2 ms
    3: {"dist": "triangular",  "min": 1.0, "mode": 2.0, "max": 4.0},
    4: {"dist": "weibull",     "shape": 1.5, "scale": 6.0},    # alpha = shape, beta = scale
    5: {"dist": "erlang",      "k": 3, "mean": 8.0},           # ASSUMPTION: mu = 8 ms is the MEAN
    6: {"dist": "gamma",       "shape": 2.0, "scale": 5.0},    # mean 10 ms
    7: {"dist": "uniform",     "a": 2.0, "b": 5.0},
}

# ---------------- Routing ----------------
P_DPI_TO_QUARANTINE = 0.10   # else -> Node 3
P_LB_TO_CLUSTER_A = 0.60     # else -> Node 5
# Fixed: 1->2, 4->7, 5->7, 6->7, 7->8
