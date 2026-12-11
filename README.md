# CSC 446 — Edge-to-Core Network Simulation (Option B)

Discrete-event simulation of a 7-node packet processing network, built from scratch in Python.

## Team & ownership
| Person | Files |
|---|---|
| A — Ethan | `engine.py`, `nodes.py` |
| B — Kevin | `distributions.py`, `arrivals.py`, `warmup.py` |
| C — Matthew | `analysis.py`, `experiments.py` |
| All | `config.py`, `interfaces.py` (change only after telling the group) |

## AI use
Our group used AI tools (e.g., Claude) to help with writing code, planning the project, and organizing the repo and README. All results in this project come from running our simulation, not from AI.

On Windows, use `py` instead of `python` in all commands below.

## Setup
```bash
python -m pip install -r requirements.txt
```

## Run
From the repo root:
```bash
python -m src.experiments
```
Results go to `output/` (not committed).

## Tests
```bash
python -m tests.test_engine
python -m tests.test_distributions --plot
python -m tests.test_arrivals --plot
python -m src.warmup 15
```

## Model settings (from the spec / notes / prof)
- Time unit: milliseconds (as in the spec)
- Node 3: K = 15 counts packets waiting + in service. The spec's K is the capacity (notes §4.3.1 call this N, the system capacity; "system" = queue + servers, note under Table 4.6)
- Node 5 Erlang: µ = 8.0 ms is the mean (given in ms, so a time, not a rate)
- Arrival pattern: per the prof, the 48 s run is one compressed peak hour, modest → high → modest
- Warm-up: 15 s, from Welch's method (see `warmup.py`)

## Assumptions (where the spec was unclear)
- **Arrival rates:** 0.40 → 0.65 → 0.40 pkt/ms, 16 s each. The prof asked us to choose our own values, so we test other peak levels to see if the conclusion changes. The peak stays under 0.75, Node 1's max
- **Node 1 log-normal:** the spec gives µ = 4.0 ms and σ = 1.2 ms but doesn't say exactly what they mean. We read them as an average of 4 ms with a spread of 1.2 ms, because they're given in ms. The other reading would make Node 1 take about 112 ms per packet, far slower than every other node
- **Node 6 blocking:** the spec lists Node 6 (Security Quarantine) as a node that Node 3 can block, but it also says, and the diagram shows, that Node 6 sends its packets to Node 7. Node 3 can block Node 2, because Node 2 feeds into Node 3. It can't block Node 6, because Node 6 doesn't feed into Node 3. We followed the routing, so Node 6 is never blocked

## Part A — Engine & network (Ethan)

### engine.py
**Goal:** run the simulation: move time forward and make things happen in the right order.

**Why:** a discrete-event simulation only changes at events (a packet arrives, a service finishes). Jumping from one event to the next is what makes the model fast and exact; nothing happens in between.

**How it fits with the rest:** it builds the network from `nodes.py`, gets random numbers from B's `Streams` and `NHPPArrivals`, and returns rows in the CSV format from `interfaces.py` for C's `experiments.py` and `analysis.py`.

**How:**
- `EventList`: a list of future events sorted by time (a heap). Ties at the same time run in the order they were scheduled
- `run_replication(rep, seed)`: one full run. Builds Nodes 1–7 and the Sink, schedules the first arrival, runs the 15 s warm-up, clears all statistics (packets already in the network stay), then runs the 48 s measurement window
- `sizes_override`: changes the number of servers at any node, e.g. `{4: 7}`, for the Part 3 upgrade designs
- `warmup` / `run_length`: optional, used by the Welch pilot runs (`warmup=0`)
- Returns one row per packet that left the network during the 48 s window (so rows ÷ 48,000 ms = throughput), and one row of statistics per node
- `python -m src.engine` runs one replication and prints each node's statistics

### nodes.py
**Goal:** model each node as a queue with servers, send packets along the right routes, and handle Node 3's full-buffer blocking.

**Why:** each node in the spec is a multi-server queue (G/G/s, M/M/s, M/G/s/K, M/G/1). Node 3 has a limited buffer (K = 15), so when it is full the node feeding it has to wait. The spec asks us to model this ("manufacturing blocking") and to watch its effect on Node 2.

**How it fits with the rest:** server counts, K, and routing probabilities come from `config.py`; service times and routing draws come from B's `Streams`.

**How:**
- `Node`: one first-come-first-served queue with `s` servers. A packet that arrives starts service if a server is free, otherwise it waits in the queue
- Routing: 1 → 2; 2 → 3 (90%) or 6 (10%); 3 → 4 (60%) or 5 (40%); 4, 5, 6 → 7; 7 → Sink (Node 8)
- **Blocking (Node 2 → Node 3):** if a Node 2 server finishes but Node 3 already holds K = 15 packets, the server keeps the packet and stays occupied, but isn't working. It joins a first-come-first-served line of blocked servers. When a packet leaves Node 3, Node 3 first moves its own next queued packet into service, then the longest-blocked Node 2 server sends its packet and is free to start its next one
- `Sink`: records each packet's exit time to get its end-to-end latency
- `build_network()`: creates Nodes 1–7 and the Sink and connects them

**Statistics (all measured over the 48 s window only):**
- L: average number in the node (waiting + in service + blocked); Lq: average number waiting
- W: average time in the node per packet, from arriving to actually moving on, so it includes time spent blocked. This is what makes L = λW hold at Node 2
- Utilization: fraction of time servers are working. Blocked time is not counted as working; it's reported separately as `blocked_frac`
- Node 3 `block_prob`: fraction of packets sent from Node 2 that found Node 3 full

**Tested:** `tests/test_engine.py`:
- A single node with random (Poisson) arrivals and exponential service matches the M/M/c formulas (L within 5%)
- L = λW holds at all 7 nodes (within 3%)
- Routing splits match `config.py`, and every packet takes a valid path
- The same seed gives exactly the same results (needed for CRN in Part 3)
- Forced blocking (1 server at Node 3, K = 3): Node 3 never holds more than K, Node 2 servers spend time blocked, Node 6 is never blocked, and L = λW still holds at Node 2

## Part B — Inputs & warm-up (Kevin)

### distributions.py
**Goal:** make the network behave randomly the way a real one does.

**Why:** in real networks, packets don't all take the same time to process. Without randomness there would be no queues or bottlenecks to study.

**How it fits with the rest:** node settings (distribution, number of servers, capacity) live in `config.py`. When a packet reaches a node, A's code asks this file for that node's service time and next node; this file looks up the node's settings and draws from the right distribution.

**How:**
- `service_time(node)`: draws one service time for that node, using its distribution and parameters from `config.py` (values taken from the spec)
- `route_dpi()` / `route_lb()`: picks the next node (Node 2: 10% to Node 6; Node 3: 60% to Node 4)
- `Streams`: a separate random number stream for each node, so in Part 3 (CRN) adding servers to one node doesn't change the random numbers used at the others

**numpy quirks:**
- Node 1 Lognormal: µ = 4.0, σ = 1.2 taken as the real mean/sd in ms (see Assumptions); `lognormal_params` converts them for numpy
- Node 2 Exponential: numpy takes the mean (2 ms), not the rate
- Node 4 Weibull: numpy's has scale 1, so multiplied by 6.0
- Node 5 Erlang: numpy has none; Erlang-3 = gamma(shape 3, scale 8/3)

**Tested:** `tests/test_distributions.py` draws 200,000 samples per node and compares their mean and sd to the theoretical values from `theory_mean_sd` (standard formulas, Law 2024). All match within 1–2%.

### arrivals.py
**Goal:** make packets arrive at Node 1 randomly, busier at some times than others.

**Why:** the spec asks for a Non-Homogeneous Poisson Process (NHPP) "emulating daily peak-hour traffic spikes". Real traffic isn't steady, and the busy periods are when queues build up.

**How it fits with the rest:** A's engine asks this file "when does the next packet arrive?" and adds it to Node 1.

**How (lecture notes sections 3.4.3–3.4.4, time-change method):**
- `rate(t)`: the arrival rate λ(t). One compressed peak hour per the prof: modest (0.40) through the warm-up and the first 16 s of the run, peak (0.65) for the next 16 s, then modest again (values in `config.py`)
- `big_lambda(t)`: Λ(t), the expected number of arrivals by time t (area under the rate, in 3 pieces like notes Example 3.24)
- `big_lambda_inv(s)`: Λ⁻¹, converts an expected-arrivals count back to a time
- `next_arrival(t_now)`: the notes' 3-step algorithm: draw U, add −ln U to Λ(t_now), convert back with Λ⁻¹. The peak fills Λ faster, so arrivals come closer together

**Tested:** `tests/test_arrivals.py` checks that `big_lambda_inv` undoes `big_lambda`, and that over 50 runs each 16 s block gets the expected number of arrivals (within 2%).

### warmup.py
**Goal:** find when to start measuring.

**Why:** each run starts with an empty network, so early packets get unrealistically short waits (as requested in the option B specifications section 3.1, the "cold-start effect")

**How (Welch's method, named in option B specifications):**
- `pilot_runs()`: 10 runs from an empty network, 80 s each, seeds 9000+ (separate from the main runs). Records average latency every 0.5 s
- `welch()`: averages the 10 runs, then smooths with a moving average (5 slots each side, about 5 s)
- `plot_welch()`: saves `output/welch.png` (like notes Fig. 8.5)

**Result:** at the modest rate the curve goes flat within ~2.5 s. We kept `WARMUP = 15 s` as a safe margin. The later rise (31–47 s) is the peak itself, not start-up bias.
