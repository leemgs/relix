`data/` contains anonymized traces and generated synthetic datasets.

- `traces/demo_metrics.csv` is created by `make demo`.
- You can place production-like anonymized traces here (`.csv` with timestamped metrics).

Schema (CSV):
```
timestamp,cpu,mem,io,latency,label
2025-09-23T15:00:00Z,0.21,0.37,0.05,12.3,0
...
```
