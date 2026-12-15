# 3. Answer writers: local open model by default, hosted APIs behind a key

Date: 2026-12-15. Status: accepted.

## Decision
- `ollama` (default): Qwen3.5 4B (3.3 GB) on our own GPU through Ollama. $0 per answer, data stays on the box.
  Chosen after a survey of the Ollama library (Dec 2026): Inkling 2 Mini (19 GB) and Qwen4 35B-A3B (36 GB) do not fit a
  16 GB card; the owner asked for one small answer model, measured in eval/results.json.
- `claude` (Claude Opus 5.5) and `openai` (model set by OPENAI_MODEL): same prompt and sources; used when a key is set.
  A Claude `refusal` stop reason becomes a handoff.
- `extractive`: no model, best source sentences with citations. CI default and outage fallback.
- All share one prompt: answer only from numbered sources, cite [n], reply in the customer's language, or NO_ANSWER.

## Consequences
Hosted-model answers are not measured yet (billed); the eval command is ready: `run_eval.py --answers --provider claude`.
