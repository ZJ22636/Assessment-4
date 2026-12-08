# Distributed HZZ Analysis with Docker and Kubernetes

A scalable version of the ATLAS Open data Higgs boson analysis (`HZZAnalysis.ipynb`).
The analysis is split into one task per data file and processed in parallel by worker containers that communicate through a RabbitMQ message queue.
The system runs with one command on either Docker Compose or Kubernetes.

Repo: https://github.com/ZJ22636/Assessment-4

---

## How it works

```
coordinator -> [tasks queue] -> N workers -> [results queue] -> aggregator -> results
```

| Coordinator | `coordinator.py` | Finds the 40 data files and queues one task per file | 

| RabbitMQ | (official image) | Message broker holding the task and result queues | 

| Worker | `worker.py` | Takes one task at a time, processed the file and returns a histogram | 

| Aggregator | `aggregator.py` | Adds all the histgorams together, saves the plot and run time | 

`analysis.py` holds the event selection from the original notebook
`messaging.py` holds the shared RabbitMQ code
All three programs built into one image from the `Dockerfile`

---

## Running with Docker Compose

One commmand builds the image, starts RabbitMQ, the coordinator, N workers and the aggregator, waits for results and then removes the containers.
```
powershell -ExecutionPolicy Bypass -File run.ps1 -Workers 4
```

Or run steps by hand:
```
docker compose up --build --scale worker=4
docker compose down
```

---

## Running on Kubernetes

Must enable Kubernetes in Docker Desktop
In `k8s/aggregator.yaml` must set the `hostPath` `path` to projects `results` folder
Run: 
```
powershell -ExecutionPolicy Bypass -File run_k8s.ps1 -Workers 4
```

---

## Output

Each run writes to the `results/` folder:
- `hzz_mass.png` final 4 lepton invariant mass plot
- `timings.csv` one line per run: `platform,workers,seconds,failed_files`

Set `FRACTION` to `"0.1"` in `docker-compose.yml` or `k8s/coordinator.yaml` for a quick test run.

Make the timing plot for timings.png
```
python plot_timings.py
```

---

## Tests

The tests check event selection and that histograms from seperate workers add up to the single process result. Must install packages first to.

```
pip install -r requirements.txt
python -m pytest
```

## Project Structure

```
├── analysis.py          event selection and histogram filling (from the notebook)
├── messaging.py         shared RabbitMQ connection and queue helpers
├── coordinator.py       finds files, queues one task per file
├── worker.py            processes one file per task
├── aggregator.py        combines results, makes the plot, records timings
├── test_analysis.py     pytest unit tests
├── plot_timings.py      plots run time against number of workers
├── Dockerfile           one image for all three programs
├── docker-compose.yml   Docker Compose setup
├── run.ps1              one-command run on Docker Compose
├── run_k8s.ps1          one-command run on Kubernetes
├── k8s/                 Kubernetes manifests
├── requirements.txt     Python packages
└── HZZAnalysis.ipynb    original single-machine notebook (baseline)
```

---

