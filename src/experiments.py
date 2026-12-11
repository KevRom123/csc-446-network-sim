"""
experiments.py  —  runs everything. Entry point.
Owner: C (Matthew)

Usage (from repo root):
    python -m src.experiments
"""
from src import config


from src import engine, interfaces
from src import analysis

import numpy as np
from pathlib import Path
import pandas as pd

import csv

# Part 3 designs: each adds 2 servers somewhere. TODO(group): pick 3 + your proposal.
DESIGNS = {
    "baseline":   {},
    "proposal":   {},          # TODO: your hypothesis
    "alt_1":      {4: config.SERVERS[4] + 2},
    "alt_2":      {5: config.SERVERS[5] + 2},
    "alt_3":      {2: config.SERVERS[2] + 1, 3: config.SERVERS[3] + 1},
}

OVERWRITE_FILES_WITH_NEW_RUN = False

csvpath1 = Path("output/packets.csv")
csvpath2 = Path("output/node_stats.csv")


# assuming reps are 0 based.
def run_part2():
    """TODO(C): 8 reps of baseline each with different seeds -> write output/packets.csv + output/node_stats.csv."""

    output_dict = {}
    for rep in range(0, 8):
        
        output_dict[rep] = engine.run_replication(rep, config.BASE_SEED + rep)#, None, None, None, None)
    

    if OVERWRITE_FILES_WITH_NEW_RUN:
        if csvpath1.exists():
            Path.unlink(csvpath1)
            csvpath1.touch()

        if csvpath2.exists():
            Path.unlink(csvpath2)
            csvpath2.touch()

        print(output_dict)
        f1 = open("output/packets.csv", "w", newline="")
        f2 = open("output/node_stats.csv", "w", newline="")
        packet_writer = csv.writer(f1)
        packet_writer.writerow(interfaces.PACKETS_CSV_COLUMNS)
        node_stat_writer = csv.writer(f2)
        node_stat_writer.writerow(interfaces.NODE_STATS_CSV_COLUMNS)
        

        for per_rep_output in output_dict.values():

            # first, write packet rows
            for packet_row in per_rep_output[0]: # 0 is the index where packets_rows is
                packet_writer.writerow(packet_row)

            for node_stat_row in per_rep_output[1]:
                node_stat_writer.writerow(node_stat_row)


    packets_dataframe = pd.read_csv("output/packets.csv")


    node_stats_dataframe = pd.read_csv("output/node_stats.csv")

    #raise NotImplementedError
    print("PART 2 stats:")
    print()
    throughput_series = analysis.throughput(packets_dataframe, config.RUN_LENGTH)
    print(f"throughput stats:\nrep  throughput\n{throughput_series.to_string(dtype=False)}")
    
    print(f"95% CI: {analysis.return_actual_interval( throughput_series.tolist() )}")

        
    print()
    latency_stats_df = analysis.latency_stats(packets_dataframe)
    print(f"latency_stats:\n{latency_stats_df}")
    print(f"mean 95% CI: {analysis.return_actual_interval(latency_stats_df['mean'].to_list())}")
    print(f"99th percentile 95% CI: {analysis.return_actual_interval(latency_stats_df['99th_prcntl'].to_list())}")
    print()
    avg_node_util_df = analysis.avg_node_util(node_stats_dataframe)
    print(f"avg_node_util:\n{avg_node_util_df}")
    print(f"avg_util 95% CI: {analysis.return_actual_interval(avg_node_util_df['avg_util'].to_list())}")
    print()


    print(f"avg_queue_length_and_block_prob:\n{analysis.avg_queue_length_and_block_prob(node_stats_dataframe)}")
    print("no CI for one value")
    print()
    littles_law_df = analysis.littles_law_table(node_stats_dataframe)
    print(f"littles_law_table showing averages per node:\n{littles_law_df}")
    print(f"L 95% CI: {analysis.return_actual_interval(littles_law_df['L'].to_list())}")
    print(f"lambda*W 95% CI: {analysis.return_actual_interval(littles_law_df['lambda*W'].to_list())}")
    print()

def run_part3():
    """TODO(C): each design, SAME seeds per rep (CRN) -> paired t-tests vs proposal."""
    raise NotImplementedError


if __name__ == "__main__":
    run_part2()
    #run_part3()
