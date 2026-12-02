"""
engine.py  —  event list + main simulation loop.
Owner: A
"""
import heapq
import itertools


class EventList:
    """Min-heap of (time, tie_breaker, callback, args)."""

    def __init__(self):
        self.heap = []
        self.counter = itertools.count()   # breaks ties so equal times stay FIFO
        self.now = 0.0

    def schedule(self, t: float, fn, *args):
        heapq.heappush(self.heap, (t, next(self.counter), fn, args))

    def run(self, until: float):
        while self.heap and self.heap[0][0] <= until:
            t, _, fn, args = heapq.heappop(self.heap)
            self.now = t
            fn(*args)
        self.now = until


def run_replication(rep: int, seed: int, sizes_override: dict | None = None):
    """
    Run ONE replication. Returns (packets_rows, node_stats_rows) matching
    interfaces.PACKETS_CSV_COLUMNS and NODE_STATS_CSV_COLUMNS.

    sizes_override: e.g. {4: 7} for the capacity-planning experiments (Part 3).

    TODO(A):
      - build Streams(seed), NHPPArrivals, the 7 Node objects + Sink
      - schedule first arrival
      - run until WARMUP, reset all stats, run RUN_LENGTH more
      - collect rows
    """
    raise NotImplementedError
