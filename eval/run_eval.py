"""Eval: retrieval modes (recall@k, MRR) and answers (expected page cited, score, handoff on out-of-scope, latency).
Usage (inside the api container): python eval/run_eval.py [--answers] [--provider ollama|claude|openai|extractive] [--out eval/results.json]"""
import argparse
import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import retrieval, service  # noqa: E402

from app.models import reranker  # noqa: E402

MODES = ["keyword", "vector", "hybrid"] + (["hybrid_rerank"] if reranker() is not None else [])


def load():
    return [json.loads(line) for line in open(Path(__file__).with_name("questions.jsonl"), encoding="utf-8")]


def retrieval_eval(qs):
    out = {}
    inscope = [q for q in qs if q["doc"]]
    for mode in MODES:
        per = {"all": [], "en": [], "other": []}
        times = []
        for q in inscope:
            t = time.perf_counter()
            docs = [h.doc_id for h in retrieval.search(q["q"], mode, k=10)]
            times.append((time.perf_counter() - t) * 1000)
            rank = next((i for i, d in enumerate(docs, 1) if d == q["doc"]), None)
            row = (rank is not None and rank <= 1, rank is not None and rank <= 5, 1 / rank if rank else 0.0)
            per["all"].append(row)
            per["en" if q["lang"] == "en" else "other"].append(row)
        out[mode] = {k: {"n": len(v), "hit@1": round(sum(r[0] for r in v) / len(v), 3), "recall@5": round(sum(r[1] for r in v) / len(v), 3),
                         "mrr@10": round(sum(r[2] for r in v) / len(v), 3)} for k, v in per.items() if v}
        out[mode]["p50_ms"] = round(statistics.median(times), 1)
        print(mode, json.dumps(out[mode]))
    return out


def answer_eval(qs, provider, model=None):
    rows = []
    for q in qs:
        r = service.handle(q["q"], "eval", provider=provider, model=model)
        rows.append({"q": q["q"], "lang": q["lang"], "expected": q["doc"], "decision": r.decision, "cited": [c["doc"] for c in r.citations],
                     "score": r.score, "grounded": r.grounded, "relevance": r.relevance, "ms": r.latency_ms, "text": r.text})
        print(f"{r.decision:8} {r.latency_ms:6} ms  {q['q'][:70]}")
    ins = [r for r in rows if r["expected"]]
    outs = [r for r in rows if not r["expected"]]
    answered = [r for r in ins if r["decision"] == "answered"]
    lat = sorted(r["ms"] for r in answered) or [0]
    summary = {
        "provider": provider, "model": model, "in_scope": len(ins), "out_of_scope": len(outs),
        "answered_in_scope": round(len(answered) / len(ins), 3),
        "correct_page_cited_when_answered": round(sum(r["expected"] in r["cited"] for r in answered) / max(len(answered), 1), 3),
        "answered_non_english": f"{sum(1 for r in answered if r['lang'] != 'en')}/{sum(1 for r in ins if r['lang'] != 'en')}",
        "out_of_scope_handed_off": round(sum(r["decision"] == "handoff" for r in outs) / max(len(outs), 1), 3),
        "avg_score_answered": round(statistics.mean(r["score"] for r in answered), 3) if answered else None,
        "latency_ms_p50": lat[len(lat) // 2], "latency_ms_p95": lat[int(len(lat) * 0.95) - 1 if len(lat) > 1 else 0],
    }
    print(json.dumps(summary, indent=1))
    return summary, rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--answers", action="store_true")
    ap.add_argument("--provider", default=None)
    ap.add_argument("--out", default="eval/results.json")
    ap.add_argument("--ollama-model", default=None)
    ap.add_argument("--skip-retrieval", action="store_true")
    a = ap.parse_args()
    qs = load()
    res = {} if a.skip_retrieval else {"retrieval": retrieval_eval(qs)}
    if a.answers:
        res["answers"], res["answer_rows"] = answer_eval(qs, a.provider, a.ollama_model)
    Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
