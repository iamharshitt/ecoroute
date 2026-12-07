# EcoRoute benchmark · 3 rounds

24 prompts per mode per round. Model IDs: `65ec06548149, 845dbda0ea48`.

| Type | Mode | Rubric passed | Request failures | Large attempts | Median ms | P95 ms | Observed input tokens | Observed output tokens |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | ollama-routed | 62/72 | 0 | 36 | 990 | 4,761 | 7,017 (72/72) | 290 (72/72) |
| code tracing | ollama-routed | 15/18 | 0 | 18 | 1,400 | 8,682 | 903 (18/18) | 93 (18/18) |
| extraction | ollama-routed | 15/18 | 0 | 0 | 467 | 4,761 | 2,655 (18/18) | 89 (18/18) |
| math | ollama-routed | 14/18 | 0 | 18 | 1,318 | 5,037 | 921 (18/18) | 57 (18/18) |
| facts | ollama-routed | 18/18 | 0 | 0 | 292 | 586 | 2,538 (18/18) | 51 (18/18) |
| All | ollama-large-only | 59/72 | 0 | 72 | 1,380 | 4,876 | 3,489 (72/72) | 300 (72/72) |
| code tracing | ollama-large-only | 15/18 | 0 | 18 | 1,380 | 8,960 | 903 (18/18) | 93 (18/18) |
| extraction | ollama-large-only | 15/18 | 0 | 18 | 1,975 | 5,155 | 891 (18/18) | 99 (18/18) |
| math | ollama-large-only | 14/18 | 0 | 18 | 1,296 | 4,835 | 921 (18/18) | 57 (18/18) |
| facts | ollama-large-only | 15/18 | 0 | 18 | 1,105 | 2,289 | 774 (18/18) | 51 (18/18) |

Latency includes model loading and fallback. Token coverage is shown as observed attempts / total attempts.
The rubric checks constrained short answers. Results apply to these prompts, model builds, and runners.

## Run provenance

[GitHub Actions run 47755068272](https://github.com/iamharshitt/ecoroute/actions/runs/47755068272) ran both modes for each round on the same Ubuntu runner. Each runner had four vCPUs. Round 1 used AMD EPYC 7763 and rounds 2 and 3 used Intel Xeon 6975P-C. Ollama was 0.40.21. The raw replies, prompt order, token counts, CPU metadata, and model IDs are in the round directories.

| Round | Routed median | Always 7B median | Routed rubric | Always 7B rubric |
| --- | ---: | ---: | ---: | ---: |
| 1 | 2,076 ms | 2,390 ms | 20/24 | 19/24 |
| 2 | 941 ms | 1,090 ms | 21/24 | 20/24 |
| 3 | 994 ms | 1,124 ms | 21/24 | 20/24 |

The 72 responses per mode are repeated evaluations of 24 distinct prompts. The pooled figures combine different CPU models. The input token totals count the system instructions used by local triage. They measure token volume and do not establish cost or energy savings.
