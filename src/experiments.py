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
OLDEST_DESIGNS = {
    "baseline":   {},
    "proposal":   {3: config.SERVERS[3] + 2},          
    "alt_1":      {4: config.SERVERS[4] + 2},
    "alt_2":      {5: config.SERVERS[5] + 2},
    "alt_3":      {2: config.SERVERS[2] + 1, 3: config.SERVERS[3] + 1},
}

OLDER_DESIGNS = {
    "baseline": {},
    "proposal": {1: config.SERVERS[1] + 2},                           #assuming node 1 is the bottleneck so add 2 to node 1 (this seems to outperform old one)
    "alt_1":    {1: config.SERVERS[1] + 1, 6: config.SERVERS[6] + 1},  #add 1 to bottleneck  and 1 to  quarantine
    "alt_2":    {1: config.SERVERS[1] + 1, 2: config.SERVERS[2] + 1}, # add 1 to bottleneck and 1 to DPI
    "alt_3":    {3: config.SERVERS[3] + 2},                            # ORIGINAL hypothesis. add both to load control 
}

DESIGNS = {
    "baseline": {},
    "proposal":    {1: config.SERVERS[1] + 1, 6: config.SERVERS[6] + 1},  # previously called alt1, this one outperformed.
    "alt_1": {1: config.SERVERS[1] + 2},    # previous proposal        
    "alt_2":    {1: config.SERVERS[1] + 1, 2: config.SERVERS[2] + 1},
    "alt_3":    {3: config.SERVERS[3] + 2},                            
}


OVERWRITE_FILES_WITH_NEW_RUN = True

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
    print(f"avg_node_util with per-node 95% CI (across reps):\n"
        f"{analysis.node_metric_ci(node_stats_dataframe, 'utilization')}")
    print()


    print(f"avg_queue_length_and_block_prob:\n{analysis.avg_queue_length_and_block_prob(node_stats_dataframe)}")
    print("no CI for one value")
    print()
    
    littles_law_df = node_stats_dataframe.copy()
    littles_law_df["lambda*W"] = littles_law_df["lambda"] * littles_law_df["W"]
    print(f"L with 95% CI per node:\n{analysis.node_metric_ci(littles_law_df, 'L')}")
    print(f"lambda*W with 95% CI per node:\n{analysis.node_metric_ci(littles_law_df, 'lambda*W')}")
    print()
    
    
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
            to_csv_and_print(OVERWRITE_FILES_WITH_NEW_RUN, folder/"packets.csv",folder/"node_stats.csv",
                             output_dict[name][peak], n_reps=5)
            print("\n\n")

    config.NHPP_PEAK_RATE = original_peak
    return output_dict

def compare_alts(peaks=(0.55, 0.65, 0.72), n_reps=8, baseline="proposal",
                 alts=("alt_1", "alt_2", "alt_3"), designs=DESIGNS, p_val_tracker=None):
    original_peak = config.NHPP_PEAK_RATE
    out = []
    smallest_p_val = None
    smallest_keys = [None, None]
    if p_val_tracker is not None:
        for peak in peaks:
            p_val_tracker[peak] = {}
    try:
        for peak in peaks:
            config.NHPP_PEAK_RATE = peak
            lat = {}
            for key in (baseline, *alts):
                frames = []
                for rep in range(n_reps):
                    rows = engine.run_replication(rep, config.BASE_SEED + rep, designs[key])[0]
                    frames.append(pd.DataFrame(rows, columns=interfaces.PACKETS_CSV_COLUMNS))
                lat[key] = analysis.latency_stats(pd.concat(frames), n_reps)
            for key in alts:

                for metric in ("99th_prcntl", "mean"):
                    # leave mean check implemented but skip it for now since it's not too important here, we're focusing on 99th percentile?
                    if metric == "mean":
                        continue
                    res = analysis.paired_t(lat[key][metric], lat[baseline][metric])
                    cur_p = res["p"]
                    

                    p_val_tracker[peak][key] = cur_p
                    if smallest_p_val == None or cur_p < smallest_p_val:
                        smallest_p_val = cur_p
                        smallest_keys[0] = peak
                        smallest_keys[1] = key

                    out.append({"peak": peak, "alt": key, "metric": metric, **res})
    finally:
        config.NHPP_PEAK_RATE = original_peak

    df = pd.DataFrame(out)
    cols = ["peak", "alt", "metric", "mean_diff", "ci_low", "ci_high", "significant", "p"]
    #print(f"\n{n_reps} reps per design. diff = alt - {baseline}; negative = alt is faster\n")
    print(df[cols].to_string(index=False))
    print(f"The smallest p value for this sim group is: {smallest_p_val} , at peak: {smallest_keys[0]} , and using alt: {smallest_keys[1]}")
    return df, smallest_keys, smallest_p_val

if __name__ == "__main__":
    #run_part2() 
    #run_part3()
    peaks= (0.55, 0.65, 0.72)
    designs_labels = {0:"OLDEST_DESIGNS", 1:"OLDER_DESIGNS", 2:"(current)DESIGNS"}
    p_val_tracker1 = {}

    print("\n")
    print(f"This next one uses the oldest, first prototype of proposal where we allocated both extra threads to load balancing")
    df1, smallest_keys1, smallest_p_val1 = compare_alts(designs=OLDEST_DESIGNS, p_val_tracker=p_val_tracker1) # last looked at designs

    print("\n")
    p_val_tracker2 = {}
    print(f"this next one uses the second prototype of proposal where we allocated both extra threads to node 1")
    df2, smallest_keys2, smallest_p_val2 = compare_alts(designs=OLDER_DESIGNS, p_val_tracker=p_val_tracker2) # previously attempted designs

    print("\n")
    p_val_tracker3 = {}
    print(f"this next one uses the second prototype of proposal where we allocated one to node1 and one to quarantine.")

    
    df3, smallest_keys3, smallest_p_val3 = compare_alts(p_val_tracker=p_val_tracker3) # latest designs

    print("\n")
    lo_keylists = [smallest_keys1, smallest_keys2, smallest_keys3]
    smallest_overall_p = min(smallest_p_val1, smallest_p_val2, smallest_p_val3)
    for index, val in enumerate((smallest_p_val1, smallest_p_val2, smallest_p_val3)):
        if val == smallest_overall_p:
            print(f"The overall smallest p value out of all sim groups was at simulation group #{index+1}, which used {designs_labels[index]} ," + \
                  f" and had peak: {lo_keylists[index][0]} , and used alt: {lo_keylists[index][1]}." + \
                     f"\nThus, sim group #{index+1} is likely the optimal configuration" )

        
        
