"""
interfaces.py  —  SHARED CONTRACT. Everyone codes against this file.
Owner: ALL (do NOT change without telling the group)

Three agreements:
  1. What a Packet holds
  2. How the engine asks for random numbers
  3. What the output CSVs look like
"""
from dataclasses import dataclass, field


# ---------- 1. Packet ----------
@dataclass
class Packet:
    pid: int
    t_arrive: float                     # time it entered Node 1 (ms)
    t_exit: float | None = None         # time it reached Sink (ms)
    path: list[int] = field(default_factory=list)   # node ids visited, e.g. [1,2,3,4,7]
    # per-node timing, filled by the engine:  node_id -> time
    t_node_in: dict[int, float] = field(default_factory=dict)
    t_node_out: dict[int, float] = field(default_factory=dict)


# ---------- 2. Random-number contract ----------
# B implements these in distributions.py / arrivals.py.
# A only ever calls:
#
#   rng = Streams(seed)                 # one object per replication
#   rng.service_time(node_id) -> float  # ms
#   rng.route_dpi()          -> int     # 3 or 6
#   rng.route_lb()           -> int     # 4 or 5
#   arr = NHPPArrivals(rng)
#   arr.next_arrival(t_now)  -> float   # absolute time of next arrival (ms)
#
# Each node gets its OWN numpy Generator stream -> needed for CRN in Part 3.


# ---------- 3. Output CSV formats ----------
# A's engine writes these; C's analysis reads them. Times in ms.
# Only records data AFTER warm-up.

PACKETS_CSV_COLUMNS = [
    "rep",          # replication number 0..N-1
    "pid",
    "t_arrive",
    "t_exit",
    "latency",      # t_exit - t_arrive
    "path",         # string like "1-2-3-4-7"
]

NODE_STATS_CSV_COLUMNS = [
    "rep",
    "node",             # 1..7
    "arrivals",         # packets that entered the node
    "departures",
    "lambda",           # arrivals / RUN_LENGTH   (pkt/ms)
    "L",                # time-avg number in node (queue + service + blocked)
    "Lq",               # time-avg number waiting in queue
    "W",                # mean time in node per packet (ms), includes blocked time
    "utilization",      # time-avg busy servers / number of servers
    "blocked_frac",     # Nodes 2 & 6: fraction of server time spent blocked (else 0)
    "block_prob",       # Node 3: fraction of transfer attempts that found it full (else 0)
]
