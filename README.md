# CSC 446 — Edge-to-Core Network Simulation (Option B)

Discrete-event simulation of a 7-node packet processing network, built from scratch in Python.

## Team & ownership
| Person | Files |
|---|---|
| A — Ethan | `engine.py`, `nodes.py` |
| B — | `distributions.py`, `arrivals.py`, `warmup.py` |
| C — | `analysis.py`, `experiments.py` |
| All | `config.py`, `interfaces.py` (change only after telling the group) |

## Setup
```bash
pip install -r requirements.txt
```

## Run
From the repo root:
```bash
python -m src.experiments
```
Results go to `output/` (not committed).

## Assumptions
- Time unit: milliseconds
- Node 1 log-normal: µ = 4.0, σ = 1.2 taken as the real mean/sd (ms)
- Node 5 Erlang: µ = 8.0 ms is the mean
- Node 3: K = 15 counts packets in queue + in service
- NHPP rate function: see `arrivals.py`
