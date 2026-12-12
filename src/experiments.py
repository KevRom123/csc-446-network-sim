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

#these older design proposals were outperformed by the alts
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

SECOND_NEWEST_DESIGNS = {
    "baseline": {},
    "proposal":    {1: config.SERVERS[1] + 1, 6: config.SERVERS[6] + 1},  # previously called alt1, this one outperformed.
    "alt_1": {1: config.SERVERS[1] + 2},    # previous proposal        
    "alt_2":    {1: config.SERVERS[1] + 1, 2: config.SERVERS[2] + 1},
    "alt_3":    {3: config.SERVERS[3] + 2},                            
}


DESIGNS = {
    "baseline": {},
    "proposal": {1: config.SERVERS[1] + 1, 6: config.SERVERS[6] + 1},
    "alt_1":    {1: config.SERVERS[1] + 2},
    "alt_2":    {1: config.SERVERS[1] + 1, 2: config.SERVERS[2] + 1},
    "alt_3":    {6: config.SERVERS[6] + 2},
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


    node3 = node_stats_dataframe[node_stats_dataframe["node"] == 3]
    print(f"Node 3 Lq with 95% CI (across reps):\n{analysis.node_metric_ci(node3, 'Lq')}")
    print(f"Node 3 blocking probability with 95% CI:\n{analysis.node_metric_ci(node3, 'block_prob')}")
    
    littles_law_df = node_stats_dataframe.copy()
    littles_law_df["lambda*W"] = littles_law_df["lambda"] * littles_law_df["W"]
    littles_law_df["rel_err"] = (littles_law_df["L"] - littles_law_df["lambda*W"]).abs() / littles_law_df["L"]
    print(f"Max Little's law relative error per node:\n{littles_law_df.groupby('node')['rel_err'].max()}")
    print(f"L with 95% CI per node:\n{analysis.node_metric_ci(littles_law_df, 'L')}")
    print(f"lambda*W with 95% CI per node:\n{analysis.node_metric_ci(littles_law_df, 'lambda*W')}")
    print()

    print(f"blocked_frac per node (backpressure):\n{analysis.node_metric_ci(node_stats_dataframe, 'blocked_frac')}")

def run_part2():
    """TODO(C): 8 reps of baseline each with different seeds -> write output/packets.csv + output/node_stats.csv."""

    output_dict = {}
    #rep = 0
    
    for rep in range(0, 8):
    #(0.55, 0.65, 0.72)
    #while rep < 8:
        
        output_dict[rep] = engine.run_replication(rep, config.BASE_SEED + rep)#, None, None, None, None)
    
    print("PART 2 stats:")
    print()
    to_csv_and_print(OVERWRITE_FILES_WITH_NEW_RUN, csvpath1, csvpath2, output_dict)
  
    
def run_part3():
    """ each design, SAME seeds per rep (CRN) -> paired t-tests vs proposal."""

    designs = {"proposal": "proposal", "alt1": "alt_1", "alt2": "alt_2", "alt3": "alt_3"}
    peaks = (0.55, 0.65, 0.72)
    original_peak = config.NHPP_PEAK_RATE
    output_dict = {name: {p: {} for p in peaks} for name in designs}

    print("PART 3 stats:")
    for peak in peaks:
        config.NHPP_PEAK_RATE = peak
        for rep in range(8):
            seed = config.BASE_SEED + rep     #since it's CRN we want to keep the same seed across different designs
            for name, key in designs.items():
                
                output_dict[name][peak][rep] = engine.run_replication(rep, seed, DESIGNS[key])

    for name in designs:
        for peak in peaks:

            folder = Path("output/pt3")/name/str(peak)
            print(f"-----{name} at peak {peak} -----")
            to_csv_and_print(OVERWRITE_FILES_WITH_NEW_RUN, folder/"packets.csv",folder/"node_stats.csv",
                             output_dict[name][peak], n_reps=8)
            print("\n\n")

    config.NHPP_PEAK_RATE = original_peak
    return output_dict

def compare_alts(peaks=(0.55, 0.65, 0.72), n_reps=8, baseline="proposal",
                 alts=("alt_1", "alt_2", "alt_3"), designs=DESIGNS,
                 metrics=("99th_prcntl",)):
    original_peak = config.NHPP_PEAK_RATE
    out = []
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
                for metric in metrics:
                    res = analysis.paired_t(lat[key][metric], lat[baseline][metric])
                    out.append({"peak": peak, "alt": key, "metric": metric, **res})
    finally:
        config.NHPP_PEAK_RATE = original_peak

    df = pd.DataFrame(out)
    cols = ["peak", "alt", "metric", "mean_diff", "ci_low", "ci_high", "significant", "p"]
    print(f"\n{n_reps} reps per design. diff = alt - {baseline}; negative = alt is faster\n")
    print(df[cols].to_string(index=False))
    return df

if __name__ == "__main__":
    run_part2() 
    run_part3()
    #compare_alts(designs=OLDEST_DESIGNS)
    #compare_alts(designs=OLDER_DESIGNS)
    #compare_alts(designs=SECOND_NEWEST_DESIGNS)
    compare_alts(designs=DESIGNS)

    compare_alts(baseline="baseline", alts=("proposal",)) # to show how the unmodified config is outperformed by the final proposal
