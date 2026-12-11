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
import copy
import csv

# Part 3 designs: each adds 2 servers somewhere. TODO(group): pick 3 + your proposal.

#this OLD_DESIGNS proposal was outperformed by the alts
OLD_DESIGNS = {
    "baseline":   {},
    "proposal":   {3: config.SERVERS[3] + 2},          
    "alt_1":      {4: config.SERVERS[4] + 2},
    "alt_2":      {5: config.SERVERS[5] + 2},
    "alt_3":      {2: config.SERVERS[2] + 1, 3: config.SERVERS[3] + 1},
}

DESIGNS = {
    "baseline": {},
    "proposal": {1: config.SERVERS[1] + 2},                           #assuming node 1 is the bottleneck so add 2 to node 1 (this works best and outperforms old one)
    "alt_1":    {1: config.SERVERS[1] + 1, 6: config.SERVERS[6] + 1},  #add 1 to bottleneck  and 1 to  quarantine
    "alt_2":    {1: config.SERVERS[1] + 1, 2: config.SERVERS[2] + 1}, # add 1 to bottleneck and 1 to DPI
    "alt_3":    {3: config.SERVERS[3] + 2},                            # ORIGINAL hypothesis. add both to load control 
}

OVERWRITE_FILES_WITH_NEW_RUN = False

csvpath1 = Path("output/packets.csv")
csvpath2 = Path("output/node_stats.csv")

def to_csv_and_print(overwrite, packetcsv_path:Path, nodecsv_path:Path, output_dict, n_reps=8):

    
    packetcsv_path.parent.mkdir(parents=True, exist_ok=True)
    nodecsv_path.parent.mkdir(parents=True, exist_ok=True)

    if overwrite:
        if packetcsv_path.exists():
            Path.unlink(packetcsv_path)
            packetcsv_path.touch()

        if nodecsv_path.exists():
            Path.unlink(nodecsv_path)
            nodecsv_path.touch()

        #print(output_dict)
        f1 = open(packetcsv_path, "w", newline="")
        f2 = open(nodecsv_path, "w", newline="")
        packet_writer = csv.writer(f1)
        packet_writer.writerow(interfaces.PACKETS_CSV_COLUMNS)
        #print("doing this\n\n\n\n\n")
        node_stat_writer = csv.writer(f2)
        node_stat_writer.writerow(interfaces.NODE_STATS_CSV_COLUMNS)
        

        for per_rep_output in output_dict.values():

            # first, write packet rows
            for packet_row in per_rep_output[0]: # 0 is the index where packets_rows is
                packet_writer.writerow(packet_row)

            for node_stat_row in per_rep_output[1]:
                node_stat_writer.writerow(node_stat_row)

        f1.close()
        f2.close()

    packets_dataframe = pd.read_csv(packetcsv_path)


    node_stats_dataframe = pd.read_csv(nodecsv_path)

    #raise NotImplementedError
    
    print()
    throughput_series = analysis.throughput(packets_dataframe, config.RUN_LENGTH, n_reps)
    print(f"throughput stats:\nrep  throughput\n{throughput_series.to_string(dtype=False)}")

    print(f"95% CI: {analysis.return_actual_interval( throughput_series.tolist() )}")

        
    
    latency_stats_df = analysis.latency_stats(packets_dataframe, n_reps)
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
    
    


# assuming reps are 0 based.
def run_part2():
    """TODO(C): 8 reps of baseline each with different seeds -> write output/packets.csv + output/node_stats.csv."""

    output_dict = {}
    #rep = 0
    
    for rep in range(0, 8):
    #(0.55, 0.65, 0.72)
    #while rep < 8:
        
        output_dict[rep] = engine.run_replication(rep, config.BASE_SEED + rep)#, None, None, None, None)
    
    """overwrite=False is set by the OVERWRITE_FILES_WITH_NEW_RUN constant"""
    print("PART 2 stats:")
    print()
    to_csv_and_print(OVERWRITE_FILES_WITH_NEW_RUN, csvpath1, csvpath2, output_dict)
    
def run_part3():
    """TODO(C): each design, SAME seeds per rep (CRN) -> paired t-tests vs proposal."""

    designs = {"proposal": "proposal", "alt1": "alt_1", "alt2": "alt_2", "alt3": "alt_3"}
    peaks = (0.55, 0.65, 0.72)
    original_peak = config.NHPP_PEAK_RATE
    output_dict = {name: {p: {} for p in peaks} for name in designs}

    print("PART 3 stats:")
    for peak in peaks:
        config.NHPP_PEAK_RATE = peak
        for rep in range(5):
            seed = config.BASE_SEED + rep     #since it's CRN we want to keep the same seed across different designs
            for name, key in designs.items():
                #output_dict[name][peak][rep] = engine.run_replication(rep, seed, OLD_DESIGNS[key]) # kept for testing and writing on the report

                output_dict[name][peak][rep] = engine.run_replication(rep, seed, DESIGNS[key])

    for name in designs:
        for peak in peaks:

            folder = Path("output/pt3")/name/str(peak)
            print(f"-----{name} at peak {peak} -----")
            to_csv_and_print(True, folder/"packets.csv",folder/"node_stats.csv",
                             output_dict[name][peak], n_reps=5)
            print("\n\n")

    config.NHPP_PEAK_RATE = original_peak
    return output_dict

if __name__ == "__main__":
    #run_part2()
    run_part3()
