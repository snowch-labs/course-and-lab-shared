# Trial results

All elapsed times are seconds. RSS is sampled renderer MiB.
Full and compact refer to the lookup table. Every run uses the complete C profile.
See the [report](README.md) for method, limits and decisions.

## CPU screen after verified residency

Rows show medians where repeated. First includes boot and execution.
CPU sums renderer CPU seconds since navigation through first output.

| Round | Change | Runs | Bash | First | Repeat | CPU | RSS |
|---:|---|---:|---:|---:|---:|---:|---:|
| 0 | Original t10 control | 3 | 7.58 | 18.47 | 3.44 | 46.96 | 1037 |
| 1 | Full offset table | 2 | 6.81 | 16.96 | 3.29 | 47.22 | 1047 |
| 2 | Seven-bank offset table | 1 | 6.37 | 15.62 | 2.97 | 43.38 | 1039 |
| 3 | First translation at 8,000 | 1 | 7.38 | 17.22 | 2.71 | 51.33 | 1055 |
| 4 | First translation at 24,000 | 1 | 7.08 | 16.87 | 3.30 | 44.02 | 1039 |
| 5 | Recompile after 1,024 misses | 1 | 6.61 | 16.93 | 3.40 | 49.65 | 1062 |
| 6 | Recompile after 8,192 misses | 1 | 6.38 | 16.76 | 3.52 | 44.03 | 1041 |
| 7 | Disable miss runs | 1 | 8.12 | 19.15 | 3.52 | 51.60 | 1038 |
| 8 | Hot threshold 65,536 | 1 | 8.19 | 20.57 | 3.92 | 63.07 | 1113 |
| 9 | Page chaining | 1 | 6.71 | 16.11 | 3.21 | 44.13 | 1045 |
| 10 | Disable bucket dispatch | 1 | 7.41 | 18.54 | 3.82 | 69.74 | 1086 |
| 11 | Disable outlining | 1 | 8.65 | 21.38 | 4.04 | 73.49 | 1136 |
| 12 | Span crossings 1,024 | 1 | 6.74 | 16.80 | 3.44 | 46.39 | 1047 |
| 13 | Disable page clusters | 1 | 6.36 | 16.64 | 3.18 | 46.07 | 1048 |
| 14 | 4,096 access entries | 1 | 6.36 | 16.32 | 3.46 | 45.05 | 1051 |
| 15 | 1,024 access entries | 1 | 6.83 | 16.54 | 3.12 | 45.52 | 1048 |
| 16 | 1,024 translation slots | 1 | 7.20 | 15.90 | 3.00 | 43.92 | 1039 |
| 17 | 1,024 slots and 4,096 access entries | 1 | 6.42 | 16.23 | 2.93 | 44.09 | 1047 |

## Demand confirmation from navigation

Three fresh sessions per configuration. Median (minimum–maximum).

| Metric | Original | Full | Compact |
|---|---:|---:|---:|
| Prompt | 8.09 (7.62–8.21) | 6.89 (6.64–7.52) | 7.21 (6.68–7.63) |
| Checked Bash command | 8.47 (7.86–8.61) | 7.09 (6.86–7.82) | 7.43 (6.88–8.04) |
| First program | 19.87 (19.02–21.94) | 16.99 (16.80–18.01) | 18.11 (17.40–18.39) |
| Compile and run | 10.57 (10.23–12.55) | 9.49 (9.02–9.54) | 9.60 (9.57–10.01) |
| Repeat | 3.26 (3.25–3.75) | 3.26 (2.95–3.40) | 3.22 (3.12–3.89) |
| Renderer CPU | 46.29 (44.82–49.94) | 41.24 (41.24–43.54) | 44.69 (41.64–45.01) |
| RSS | 716.81 (712.46–719.01) | 716.19 (710.71–719.58) | 720.64 (719.62–720.97) |
| First body MiB | 43.65 (43.65–43.65) | 43.66 (43.66–43.66) | 43.65 (43.65–43.65) |

## Replication from navigation

Two further pairs in opposite order after candidate selection.
Five-run summaries include the first three for each build.
The separate disk controls use a different batch and are excluded.

| Metric | Original extra pair of runs | Full extra pair of runs | Original five | Full five |
|---|---|---|---|---|
| Prompt | 10.205, 8.646 | 9.379, 7.663 | 8.213 (7.625–10.205) | 7.517 (6.642–9.379) |
| Checked Bash command | 10.458, 8.944 | 10.028, 7.912 | 8.608 (7.863–10.458) | 7.816 (6.856–10.028) |
| First program | 24.206, 20.758 | 22.519, 21.816 | 20.758 (19.022–24.206) | 18.010 (16.798–22.519) |
| Compile and run | 12.961, 11.033 | 11.616, 13.167 | 11.033 (10.233–12.961) | 9.543 (9.022–13.167) |
| Repeat | 3.856, 4.076 | 3.278, 3.930 | 3.752 (3.247–4.076) | 3.278 (2.951–3.930) |
| Renderer CPU | 56.530, 48.430 | 53.330, 51.880 | 48.430 (44.820–56.530) | 43.540 (41.240–53.330) |
| RSS | 694.738, 712.289 | 690.605, 692.375 | 712.457 (694.738–719.008) | 710.707 (690.605–719.582) |

## CPU samples

One fresh RAM run each. Shares of renderer leaf samples, including idle.
Inlining can move costs to another symbol. Shell includes the init interval.

| Round | Through | Samples | Lookup | Long step | Page dispatch | Translation |
|---:|---|---:|---:|---:|---:|---:|
| 0 | init | 4445 | 12.8% | 11.2% | 10.1% | 2.9% |
| 0 | shell | 6336 | 14.6% | 11.8% | 12.1% | 2.8% |
| 0 | first | 8285 | 12.1% | 12.0% | 10.0% | 2.4% |
| 0 | repeat | 2727 | 13.1% | 10.3% | 11.4% | 2.1% |
| 1 | init | 3671 | 1.3% | 14.1% | 14.4% | 2.3% |
| 1 | shell | 5185 | 1.4% | 15.1% | 16.3% | 2.4% |
| 1 | first | 7111 | 1.2% | 13.5% | 10.9% | 2.8% |
| 1 | repeat | 2500 | 1.2% | 11.2% | 11.6% | 2.8% |
| 2 | init | 3456 | 1.3% | 15.7% | 10.3% | 2.7% |
| 2 | shell | 5063 | 1.5% | 16.1% | 11.9% | 2.7% |
| 2 | first | 7548 | 1.3% | 14.0% | 11.5% | 2.7% |
| 2 | repeat | 2491 | 0.8% | 12.7% | 10.9% | 2.2% |

## C layer from navigation

Demand controls bracket the three storage trials. The table includes both controls.

| Round | Change | Bash | First | Compile | Repeat | RSS | First body MiB |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | Full offset table | 7.66 | 18.89 | 10.27 | 3.14 | 717 | 43.66 |
| 18 | 64 KiB blocks | 7.00 | 18.60 | 10.79 | 3.16 | 707 | 43.67 |
| 19 | Store cc1 uncompressed | 7.52 | 18.74 | 10.38 | 3.73 | 725 | 56.03 |
| 20 | Store five tools uncompressed | 7.20 | 19.23 | 10.87 | 3.63 | 730 | 57.24 |
| 1 | Full offset table | 7.17 | 19.09 | 11.07 | 3.00 | 709 | 43.66 |
