"""
experiments.py  —  runs everything. Entry point.
Owner: C

Usage (from repo root):
    python -m src.experiments
"""
from src import config


# Part 3 designs: each adds 2 servers somewhere. TODO(group): pick 3 + your proposal.
DESIGNS = {
    "baseline":   {},
    "proposal":   {},          # TODO: your hypothesis
    "alt_1":      {4: config.SERVERS[4] + 2},
    "alt_2":      {5: config.SERVERS[5] + 2},
    "alt_3":      {2: config.SERVERS[2] + 1, 3: config.SERVERS[3] + 1},
}


def run_part2():
    """TODO(C): 8 reps of baseline -> write output/packets.csv + output/node_stats.csv."""
    raise NotImplementedError


def run_part3():
    """TODO(C): each design, SAME seeds per rep (CRN) -> paired t-tests vs proposal."""
    raise NotImplementedError


if __name__ == "__main__":
    run_part2()
    run_part3()
