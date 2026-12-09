"""
nodes.py  —  queue nodes, routing, and Node 3 blocking.
Owner: A (Ethan)

Each network node is a multi-server FIFO queue (`Node`). Node 8 is a `Sink`
that just timestamps packets as they leave the system.

BLOCKING RULE (manufacturing blocking, Node 2 -> Node 3):
  When a server at Node 2 finishes but Node 3 is full (K packets):
    - the server KEEPS the packet and stays occupied, but is "blocked" (not working)
    - it joins Node 3's FIFO list of blocked upstream servers
  When Node 3 frees a spot (one of its packets leaves for Node 4/5):
    - Node 3 first moves its own queue head into the freed server (FIFO)
    - then the first blocked upstream server hands its packet over
    - that upstream server is now free -> starts its next packet (if any in queue)

  Node 6 only routes to Node 7 (per the topology figure), so in practice
  only Node 2 can be blocked. The code is generic, though: any node whose
  next hop has finite capacity gets blocked the same way.

STATISTICS (all reset at the end of warm-up):
  Time-weighted areas, updated just before every state change:
    area_L        number in node = queue + working servers + blocked servers
    area_Lq       number waiting in queue (blocked packets are NOT counted here)
    area_busy     working servers  -> utilization = area_busy / (c * T)
    area_blocked  blocked servers  -> blocked_frac = area_blocked / (c * T)
  Per-packet:
    W = mean of (t_node_out - t_node_in) over packets that LEFT the node during
        the measurement window. t_node_out is the moment the packet actually
        moves to the next node, so W includes time spent blocked.
  Node 3 only:
    block_prob = transfer attempts that found Node 3 full / all transfer attempts
"""
from __future__ import annotations

from collections import deque
from src import config


class Node:
    def __init__(self, node_id: int, n_servers: int, sim, streams, capacity: int | None = None):
        self.id = node_id
        self.c = n_servers
        self.capacity = capacity          # None = infinite (only Node 3 is finite)
        self.sim = sim                    # EventList
        self.rng = streams
        self.network = None               # dict node_id -> Node/Sink, set by the engine
        self.queue = deque()
        self.busy = 0                     # servers working
        self.blocked = 0                  # servers holding a finished packet
        self.blocked_upstream = deque()   # (Node 3 only) (upstream_node, pkt) waiting to send
        self.reset_stats()

    # ------------------------------------------------------------------ state
    def number_in_node(self) -> int:
        return len(self.queue) + self.busy + self.blocked

    def can_accept(self) -> bool:
        """True if there is room (always True unless finite capacity)."""
        return self.capacity is None or self.number_in_node() < self.capacity

    def request_entry(self) -> bool:
        """Called by an upstream server that wants to send a packet here.
        Same as can_accept(), but also counts the attempt for block_prob."""
        self.attempts += 1
        ok = self.can_accept()
        if not ok:
            self.blocked_attempts += 1
        return ok

    def next_node(self) -> int:
        """Routing: 1->2, 2->{3,6}, 3->{4,5}, 4/5/6->7, 7->8 (Sink)."""
        if self.id == 1:
            return 2
        if self.id == 2:
            return self.rng.route_dpi()
        if self.id == 3:
            return self.rng.route_lb()
        if self.id in (4, 5, 6):
            return 7
        if self.id == 7:
            return 8
        raise ValueError(f"no route from node {self.id}")

    # ----------------------------------------------------------------- events
    def arrive(self, pkt):
        """Packet enters this node: start service if a server is free, else queue."""
        self._update_areas()
        now = self.sim.now
        pkt.t_node_in[self.id] = now
        pkt.path.append(self.id)
        self.arrivals += 1
        if self.busy + self.blocked < self.c:
            self._start_service(pkt)
        else:
            self.queue.append(pkt)

    def finish_service(self, pkt):
        """Service done: send the packet on, or become blocked if the next node is full."""
        self._update_areas()
        self.busy -= 1
        target = self.network[self.next_node()]
        if target.request_entry():
            self._depart(pkt, target)
            self._start_next()
            self._release_one_blocked_upstream()
        else:
            # Manufacturing blocking: hold the packet and the server.
            self.blocked += 1
            target.blocked_upstream.append((self, pkt))

    def _unblock(self, pkt, target):
        """Called by a downstream node that just freed a spot for our blocked packet."""
        self._update_areas()
        self.blocked -= 1
        self._depart(pkt, target)
        self._start_next()
        self._release_one_blocked_upstream()

    # ---------------------------------------------------------------- helpers
    def _start_service(self, pkt):
        self.busy += 1
        self.sim.schedule(self.sim.now + self.rng.service_time(self.id), self.finish_service, pkt)

    def _start_next(self):
        """A server just became free: take the next queued packet, if any."""
        if self.queue and self.busy + self.blocked < self.c:
            self._start_service(self.queue.popleft())

    def _depart(self, pkt, target):
        """Packet leaves this node for `target`. Counts toward W (window departures)."""
        now = self.sim.now
        pkt.t_node_out[self.id] = now
        self.departures += 1
        self.sum_W += now - pkt.t_node_in[self.id]
        target.arrive(pkt)

    def _release_one_blocked_upstream(self):
        """A packet just left this node. If we are finite and someone upstream is
        blocked on us, let the longest-blocked server send its packet now.
        Called AFTER _start_next(), so our own queue head gets the freed server
        first (FIFO); the unblocked packet then starts or joins the back of the queue.

        Invariant: blocked_upstream is non-empty only while this node is full,
        because every freed spot is handed to a blocked server immediately."""
        if self.capacity is not None and self.blocked_upstream and self.can_accept():
            up, pkt = self.blocked_upstream.popleft()
            up._unblock(pkt, self)

    # ------------------------------------------------------------------ stats
    def _update_areas(self):
        now = self.sim.now
        dt = now - self.last_t
        if dt > 0:
            self.area_L += dt * self.number_in_node()
            self.area_Lq += dt * len(self.queue)
            self.area_busy += dt * self.busy
            self.area_blocked += dt * self.blocked
        self.last_t = now

    def reset_stats(self):
        """Called at end of warm-up. Keeps the current state, zeroes the counters."""
        self.t_reset = self.sim.now
        self.last_t = self.sim.now
        self.area_L = self.area_Lq = self.area_busy = self.area_blocked = 0.0
        self.arrivals = 0
        self.departures = 0
        self.sum_W = 0.0
        self.attempts = 0
        self.blocked_attempts = 0

    def stats_row(self, rep: int) -> list:
        """One row matching interfaces.NODE_STATS_CSV_COLUMNS, covering reset -> now."""
        self._update_areas()
        T = self.sim.now - self.t_reset
        is_finite = self.capacity is not None
        return [
            rep,
            self.id,
            self.arrivals,
            self.departures,
            self.arrivals / T,                                       # lambda
            self.area_L / T,                                         # L
            self.area_Lq / T,                                        # Lq
            self.sum_W / self.departures if self.departures else float("nan"),  # W
            self.area_busy / (self.c * T),                           # utilization
            self.area_blocked / (self.c * T),                        # blocked_frac
            (self.blocked_attempts / self.attempts if self.attempts else 0.0) if is_finite else 0.0,
        ]


class Sink:
    """Node 8: final departure. Keeps packets that exit during the measurement window."""

    id = 8

    def __init__(self, sim):
        self.sim = sim
        self.blocked_upstream = deque()   # never used; Sink is never full
        self.completed = []
        self.recording = False

    def request_entry(self) -> bool:
        return True

    def can_accept(self) -> bool:
        return True

    def arrive(self, pkt):
        pkt.t_exit = self.sim.now
        if self.recording:
            self.completed.append(pkt)

    def reset_stats(self):
        self.completed = []
        self.recording = True


def build_network(sim, streams, sizes_override: dict | None = None,
                  node3_capacity: int | None = None):
    """Create Nodes 1-7 + Sink and wire them together. Returns (nodes dict, sink)."""
    sizes = dict(config.SERVERS)
    if sizes_override:
        sizes.update(sizes_override)
    K = config.NODE3_CAPACITY_K if node3_capacity is None else node3_capacity
    nodes = {n: Node(n, sizes[n], sim, streams, capacity=K if n == 3 else None)
             for n in range(1, 8)}
    sink = Sink(sim)
    network = {**nodes, 8: sink}
    for node in nodes.values():
        node.network = network
    return nodes, sink
