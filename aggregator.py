#Collect and combine histogram for final plot and stop workers
#Read results until every file is done, no faults as only report when finish 
#succesfully, add histograms together to make final hist. Tell workers to stop
#and draw final histogram, print significance and record time

import csv
import json
import os
import time
import matplotlib
#draw to file
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import AutoMinorLocator
from analysis import Bin_centres, Bin_Edges, lumi, Nbins, defs, Step
from messaging import Control_Exchange, Result_Queue, connect, declare_everything

Output_Dir = os.environ.get("Output_Dir", "/results")


Signal = r'Signal ($m_H$ = 125 GeV)'

#Read results queue until all expected files reported
def collect_results(channel):
    totals = {name: {"counts": np.zeros(Nbins), "sum_weights_sqrd": np.zeros(Nbins)}
              for name in defs}
    expected, received = None, 0
    info ={"errors": [], "workers": set(), "start_time": time.time(), "fraction": 1.0}
    
    #read results queue one at a time
    for method, properties, body in channel.consume(Result_Queue):
        msg = json.loads(body)
        if msg["type"] == "expected":
            expected = msg["n_tasks"]
            info["start_time"] = msg["start_time"]
            info["fraction"] = msg["fraction"]
        else:
            received += 1
            info["workers"].add(msg["worker"])
            if "error" in msg:
                info["errors"].append(msg["url"])
            else:
                #Hist with same bins just add
                totals[msg["sample"]]["counts"] += np.array(msg["counts"])
                totals[msg["sample"]]["sum_weights_sqrd"] += np.array(msg["sum_weights_sqrd"])
            print(f"Aggregator: {received}/{expected} files done " f"({msg['worker']}, {msg['seconds']}s)")
        channel.basic_ack(delivery_tag=method.delivery_tag)
        if expected is not None and received >= expected:
            break
        
    channel.cancel()
    return totals, len(info["workers"]), time.time() - info["start_time"], info["errors"]


def make_plot(totals, path):
    #Make final plot from summed hist
    simulated = [name for name in defs if name != "Data"]
    data = totals["Data"]["counts"]
    sim_total = sum(totals[n]["counts"] for n in simulated)
    sim_error = np.sqrt(sum(totals[n]["sum_weights_sqrd"] for n in simulated))
    
    fig, ax = plt.subplots(figsize=(10,6))
    ax.hist([Bin_centres] * len(simulated), bins=Bin_Edges, stacked=True,
            weights=[totals[n]["counts"] for n in simulated],
            color=[defs[n]["color"] for n in simulated],
            label = simulated)
    ax.bar(Bin_centres, 2 * sim_error, bottom=sim_total - sim_error,
           width=Step, color="none", hatch="///", label="Simulation Uncertainty")
    ax.errorbar(Bin_centres, data, yerr=np.sqrt(data), fmt="ko",
                label="Data")
    ax.set_xlabel("Four-lepton invariant mass [GeV]")
    ax.set_ylabel(f"Events / {Step} GeV")
    ax.set_title("H -> ZZ* -> 4 leptons (distributed analysis)")
    ax.legend()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    
def significance(totals):
    #signal / sqrt background between 120 130 GeV around higgs mass
    window = (Bin_centres > 120) & (Bin_centres < 130)
    signal = totals[Signal]["counts"][window].sum()
    background = sum(totals[n]["counts"][window].sum() for n in defs if n not in ("Data", Signal))
    return signal / np.sqrt(background)

def main():
    os.makedirs(Output_Dir, exist_ok=True)
    connection = connect()
    channel= connection.channel()
    declare_everything(channel)
    
    totals, n_workers, seconds, errors = collect_results(channel)
    
    #tell all workers shut down
    channel.basic_publish(exchange=Control_Exchange, routing_key="", 
                          body=json.dumps({"type": "stop"}))
    connection.close()
    
    make_plot(totals, f"{Output_Dir}/hzz_mass.png")
    platform = os.environ.get("PLATFORM", "compose")
    print(f"Done: {n_workers} workers, {seconds:.1f}s, "
          f"significance = {significance(totals):.2f}, failed files = {len(errors)}")
    if errors:
        print("WARNING: these files failed:", errors)
    with open(f"{Output_Dir}/timings.csv", "a") as f:
        f.write(f"{platform},{n_workers},{seconds:.1f},{len(errors)}\n")
    
        
if __name__ == "__main__":
    main()
    
    
    