"""
nodes.py  —  queue nodes, routing, and Node 3 blocking.
Owner: A

BLOCKING RULE (Nodes 2 & 6 -> Node 3):
  When a server at Node 2 (or 6) finishes but Node 3 is full (K packets):
    - the server KEEPS the packet and stays occupied, but is "blocked" (not working)
    - it joins Node 3's FIFO list of blocked upstream servers
  When Node 3 frees a spot:
    - the first blocked server hands its packet over
    - that server is now free -> starts its next packet (if any in queue)
  Node 6 only routes to Node 7 per the spec, so check with the group whether
  Node 6 can ever actually be blocked. Write the decision in the report.
"""
from collections import deque


class Node:
    def __init__(self, node_id: int, n_servers: int, sim, streams, capacity: int | None = None):
        self.id = node_id
        self.c = n_servers
        self.capacity = capacity          # None = infinite (only Node 3 is finite)
        self.sim = sim                    # EventList
        self.rng = streams
        self.queue = deque()
        self.busy = 0                     # servers working
        self.blocked = 0                  # servers holding a finished packet
        self.blocked_upstream = deque()   # (Node 3 only) upstream nodes waiting to send
        # TODO(A): time-weighted stat accumulators (area under L, Lq, busy)

    def can_accept(self) -> bool:
        """TODO(A): True if there is room (always True unless finite capacity)."""
        raise NotImplementedError

    def arrive(self, pkt):
        """TODO(A): record t_node_in, start service if free server else queue."""
        raise NotImplementedError

    def finish_service(self, pkt):
        """TODO(A): pick next node; if it can't accept -> become blocked."""
        raise NotImplementedError

    def next_node(self) -> int:
        """TODO(A): use rng.route_dpi() / rng.route_lb() / fixed routes from config."""
        raise NotImplementedError

    def reset_stats(self):
        """TODO(A): called at end of warm-up."""
        raise NotImplementedError
