#plot run time against number of workers
import csv
import matplotlib.pyplot as plt

runs = {}
with open("results/timings.csv") as f:
    for platform, workers, seconds, failed in csv.reader(f):
        if failed != "0":
            continue    # skip runs where files failed
        runs.setdefault(platform, []).append((int(workers), float(seconds)))

fig, ax = plt.subplots(figsize=(7, 4.5))
for platform, points in runs.items():
    points.sort()
    ax.plot([w for w, s in points], [s for w, s in points], "o-", label=platform)
ax.axhline(228, color="grey", linestyle="--", label="largest single file (228 s)")
ax.set_xlabel("Number of workers")
ax.set_ylabel("Run time [s]")
ax.set_ylim(bottom=0)
ax.legend()
fig.savefig("results/timings.png", dpi=150)