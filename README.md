# EcoRoute

## See EcoRoute in action

[Try the interactive demo](https://ecoroute-harshit-malviya.frankforum4.chatgpt.site) · [Watch the 90-second walkthrough](https://ecoroute-harshit-malviya.frankforum4.chatgpt.site/#walkthrough) · [Benchmark report and raw traces](evidence/ollama-short-answer/report.md)

EcoRoute tries a small local model first when a prompt looks simple. It uses the larger model when a prompt looks harder or the small model cannot give a usable answer.

In three paired rounds on 24 short-answer prompts, routing cut 7B attempts from **72 to 36** and median response time from **1.38 s to 0.99 s**. It passed **62/72** checks versus **59/72** for always using 7B, but used more input tokens. The walkthrough shows saved responses from that benchmark plus two separately labeled failure tests. This was a local Ollama benchmark, not a production test.

EcoRoute is a local-first prototype for routing a batch of prompts. A keyword and length filter sends potentially complex prompts to the heavier configured Fireworks model. Other prompts go to a local Ollama model first. A local escalation signal or failed response routes the original prompt to the cheaper configured Fireworks model.

On a published 10-prompt Ollama run, routing used the 7B model on 4 prompts versus 10 for the baseline. Median latency was 3.72 s versus 25.27 s, while p95 rose to 73.88 s from 68.84 s. Manual scoring passed 8/10 routed answers and 9/10 baseline answers. The run was a single pass per mode, included model loading, and measured local inference. See the [run](https://github.com/iamharshitt/ecoroute/actions/runs/42674309040) and [per-prompt rubric](https://github.com/iamharshitt/ecoroute/pull/1).

## Repeated short-answer benchmark

The [repeated benchmark workflow](https://github.com/iamharshitt/ecoroute/actions/workflows/portfolio-benchmark.yml) runs three paired rounds on 24 labeled prompts covering facts, extraction, arithmetic, and code tracing. Each round shuffles the same prompts with a recorded seed and matches their order across modes. It alternates which mode runs first. The report includes per-type exact-answer scores, large-model calls, failures, latency, and observed Ollama token counts with coverage. The short-answer rubric makes grading repeatable and leaves open-ended quality outside its scope.

In the [published run](evidence/ollama-short-answer/report.md), routing used the 7B model on 36/72 requests versus 72/72, with 62/72 rubric passes versus 59/72. Pooled median latency was 990 ms versus 1,380 ms, and p95 was 4,761 ms versus 4,876 ms. Observed input tokens increased from 3,489 to 7,017. The same 24 prompts repeat across the three rounds, and the score reflects the fixed short-answer rubric.

Rebuild the table from the archived raw results with `python portfolio_benchmark.py report evidence/ollama-short-answer/round-{1,2,3}` in Bash.

With both Ollama models available and the dependencies installed, reproduce a round and report locally.

```sh
python portfolio_benchmark.py run 1 benchmark-output/round-1
python portfolio_benchmark.py report benchmark-output/round-1
```

## Run a benchmark without Docker or an API key

Install [Ollama for Windows](https://docs.ollama.com/windows), start Ollama, and run these commands in PowerShell from the repository root. Python 3.10 or later is required.

```powershell
ollama pull qwen2.5:1.5b
ollama pull qwen2.5:7b
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py --mode ollama-routed --input input/tasks.json --output output/ollama-routed.json
.\.venv\Scripts\python.exe main.py --mode ollama-large-only --input input/tasks.json --output output/ollama-large-only.json
.\.venv\Scripts\python.exe benchmark.py output/ollama-routed.json --baseline output/ollama-large-only.json
```

The routed run tries the small model on simple prompts and uses the large model for complex prompts or when the small model escalates or fails. The baseline uses the same large model and settings for every nonempty prompt. Both runs process one prompt at a time. Set `LOCAL_MODEL` and `OLLAMA_LARGE_MODEL` to use different installed models. Use the same settings for both runs. The report counts large-model attempts and failures and compares per-task processing latency. Model loading can affect timings, so repeat both runs under comparable conditions for a performance claim.

For answer quality, grade both answers for each task against the same expected result. Use automated checks for code and exact-answer tasks where possible. This benchmark measures local inference only.

## Run a batch

Build the image and run these commands from a POSIX shell in the repository root. Set FIREWORKS_API_KEY in your environment before running a batch that may use the cloud. Set ALLOWED_MODELS to a comma-separated list of model IDs available to your Fireworks account if you need to override the defaults in config.py. The first model is used for the cheaper route and the last for the heavier route.

```sh
docker build -t ecoroute-agent .
docker run --rm -e FIREWORKS_API_KEY -e ALLOWED_MODELS \
  -v "$PWD/input:/input:ro" -v "$PWD/output:/output" ecoroute-agent
python benchmark.py output/results.json
```

The runner reads input/tasks.json and writes output/results.json. Cloud routes transmit the original prompt to the configured provider. The local stage uses Qwen2.5:1.5B by default and receives the full prompt on eligible routes. Prompts over 2,000 characters go directly to the configured heavier model.

## Read the benchmark

The checked-in sample records six successful local results and four successful cloud results. The benchmark counts the recorded routes, separates errors, and reports the local share of all results. The sample does not measure answer quality, latency, token usage, or cost. Measuring savings would require a cloud-only baseline on the same prompts and observed usage for both runs.

## Compare routing with a cloud-only baseline

Set FIREWORKS_API_KEY and use the same input and cloud model configuration in both runs. The baseline uses the configured heavier model for every nonempty prompt.

```sh
docker run --rm -e FIREWORKS_API_KEY -e ALLOWED_MODELS \
  -v "$PWD/input:/input:ro" -v "$PWD/output:/output" \
  ecoroute-agent --mode routed --output /output/routed.json
docker run --rm -e FIREWORKS_API_KEY -e ALLOWED_MODELS \
  -v "$PWD/input:/input:ro" -v "$PWD/output:/output" \
  ecoroute-agent --mode cloud-only --output /output/cloud-only.json
python benchmark.py output/routed.json --baseline output/cloud-only.json
```

The comparison checks that task IDs and prompt hashes match. For cloud runs it also checks the recorded endpoint fingerprint, model IDs, and concurrency. Regenerate older paired cloud results with the current runner. Standalone reports still accept older results. It reports route counts, failures, median and p95 processing latency, and observed cloud input and output tokens for each run. Processing latency includes inference and retries after a task acquires its concurrency slot. It excludes queue time and startup. Token totals cover reported usage from final cloud responses. Usage missing from those responses or incurred by failed retry attempts can be absent from the totals. Compare answer quality separately with a fixed scoring rubric before drawing conclusions about the routing trade-off.

The batch runner validates inputs before inference and rejects duplicate task IDs. Results retain input order and replace the previous output only after the full batch finishes.
