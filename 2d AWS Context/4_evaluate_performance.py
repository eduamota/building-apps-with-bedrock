"""Benchmark PostgreSQL (pgvector) RAG vs. Live AWS Context on a shared golden dataset.

Compares 3 live systems across 3 query buckets:
  1. Postgres pgvector (Vector-only HNSW cosine top-3)
  2. Postgres pgvector Hybrid (HNSW cosine + PostgreSQL FTS via RRF top-3)
  3. Live AWS Context (boto3.client('context').agentic_retrieve)

Metrics per bucket:
  - p50 / p95 retrieval & execution latency (ms)
  - Source Recall@K (ground-truth nodes/docs found)
  - Keyword Coverage (fraction of expected facts present in retrieved context)
  - Analytical Exact Match (exact numeric answer for structured + unstructured queries)
  - Deprecated-Doc Pollution Rate (how often deprecated docs leak into results)

Usage:
  python 4_evaluate_performance.py --context-id ac-xxxxxxxxxxxxxxxx --region us-east-1
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

import boto3
import psycopg2
from botocore.config import Config
from dotenv import load_dotenv

from seed_postgres_rag import DATABASE_URL, DATASET_PATH, local_embed, to_pgvector_literal

load_dotenv()

RESULTS_JSON = Path(__file__).parent / "eval_results.json"
RESULTS_MD = Path(__file__).parent / "eval_results.md"


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(round((p / 100.0) * (len(ordered) - 1)))))
    return ordered[idx]


def pgvector_search(cur, query: str, top_k: int = 3) -> dict:
    """Pure vector similarity search using pgvector HNSW cosine distance."""
    t0 = time.perf_counter()
    q_vec = to_pgvector_literal(local_embed(query))
    cur.execute(
        """
        SELECT doc_id, title, status, content, 1 - (embedding <=> %s::vector) AS score
        FROM rag_documents
        ORDER BY embedding <=> %s::vector
        LIMIT %s;
        """,
        (q_vec, q_vec, top_k),
    )
    rows = cur.fetchall()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return {
        "latency_ms": elapsed_ms,
        "sources": [r[0] for r in rows],
        "deprecated_hit": any(r[2] == "deprecated" for r in rows),
        "context_text": "\n".join(f"[{r[0]}] {r[1]}: {r[3]}" for r in rows),
        "numeric_answer": None,
    }


def pgvector_hybrid_search(cur, query: str, top_k: int = 3) -> dict:
    """Hybrid search combining pgvector cosine similarity + PostgreSQL full-text ts_rank via RRF."""
    t0 = time.perf_counter()
    q_vec = to_pgvector_literal(local_embed(query))
    cur.execute(
        """
        WITH vec AS (
            SELECT doc_id, ROW_NUMBER() OVER (ORDER BY embedding <=> %s::vector) AS r_vec
            FROM rag_documents
            LIMIT 10
        ),
        fts AS (
            SELECT doc_id, ROW_NUMBER() OVER (ORDER BY ts_rank(tsv, websearch_to_tsquery('english', %s)) DESC) AS r_fts
            FROM rag_documents
            WHERE tsv @@ websearch_to_tsquery('english', %s)
            LIMIT 10
        ),
        fused AS (
            SELECT
                COALESCE(vec.doc_id, fts.doc_id) AS doc_id,
                COALESCE(1.0 / (60 + vec.r_vec), 0.0) + COALESCE(1.0 / (60 + fts.r_fts), 0.0) AS rrf_score
            FROM vec
            FULL OUTER JOIN fts ON vec.doc_id = fts.doc_id
        )
        SELECT d.doc_id, d.title, d.status, d.content, f.rrf_score
        FROM fused f
        JOIN rag_documents d ON d.doc_id = f.doc_id
        ORDER BY f.rrf_score DESC
        LIMIT %s;
        """,
        (q_vec, query, query, top_k),
    )
    rows = cur.fetchall()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return {
        "latency_ms": elapsed_ms,
        "sources": [r[0] for r in rows],
        "deprecated_hit": any(r[2] == "deprecated" for r in rows),
        "context_text": "\n".join(f"[{r[0]}] {r[1]}: {r[3]}" for r in rows),
        "numeric_answer": None,
    }


def live_aws_context_query(context_client, agent_context_id: str, eval_item: dict) -> dict:
    """Run live boto3.client('context').agentic_retrieve against a real Agent Context."""
    t0 = time.perf_counter()
    resp = context_client.agentic_retrieve(
        agentContextId=agent_context_id,
        messages=[{"role": "USER", "content": eval_item["query"]}],
        retrievalConfiguration={"maxIterations": 5},
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    raw_text = json.dumps(resp, default=str)

    # Match expected source identifiers (or table/policy names) referenced in the response
    raw_lower = raw_text.lower()
    found_sources = [
        s for s in eval_item["expected_sources"]
        if s.lower() in raw_lower or s.split(":")[-1].lower() in raw_lower
    ]

    numeric_answer = None
    if eval_item.get("expected_numeric") is not None:
        target_str = str(eval_item["expected_numeric"])
        if target_str in raw_text.replace(",", ""):
            numeric_answer = float(eval_item["expected_numeric"])

    return {
        "latency_ms": elapsed_ms,
        "sources": found_sources,
        "deprecated_hit": "net_revenue_legacy" in raw_lower or "deprecated 2023" in raw_lower,
        "context_text": raw_text,
        "numeric_answer": numeric_answer,
    }


def score_result(eval_item: dict, result: dict) -> dict:
    expected_sources = set(eval_item["expected_sources"])
    retrieved_sources = set(result["sources"])
    source_recall = len(expected_sources & retrieved_sources) / max(1, len(expected_sources))

    text_lower = result["context_text"].lower().replace(",", "")
    keywords = eval_item["expected_keywords"]
    kw_hits = sum(1 for kw in keywords if kw.lower() in text_lower)
    keyword_coverage = kw_hits / max(1, len(keywords))

    analytical_exact = None
    if eval_item.get("expected_numeric") is not None:
        analytical_exact = (
            result["numeric_answer"] is not None
            and abs(result["numeric_answer"] - float(eval_item["expected_numeric"])) < 1e-6
        )

    return {
        "latency_ms": result["latency_ms"],
        "source_recall": source_recall,
        "keyword_coverage": keyword_coverage,
        "analytical_exact": analytical_exact,
        "deprecated_hit": result["deprecated_hit"],
        "retrieved_sources": result["sources"],
    }


def aggregate_metrics(records: list[dict]) -> dict:
    latencies = [r["latency_ms"] for r in records]
    analytical_vals = [r["analytical_exact"] for r in records if r["analytical_exact"] is not None]
    return {
        "queries": len(records),
        "p50_ms": round(percentile(latencies, 50), 2),
        "p95_ms": round(percentile(latencies, 95), 2),
        "avg_source_recall": round(statistics.mean(r["source_recall"] for r in records) * 100, 1),
        "avg_keyword_coverage": round(statistics.mean(r["keyword_coverage"] for r in records) * 100, 1),
        "analytical_exact_pct": (
            round(sum(1 for v in analytical_vals if v) / len(analytical_vals) * 100, 1)
            if analytical_vals
            else None
        ),
        "deprecated_leak_pct": round(
            sum(1 for r in records if r["deprecated_hit"]) / max(1, len(records)) * 100, 1
        ),
    }


def format_markdown_report(summary: dict, agent_context_id: str, region: str, pg_runs: int) -> str:
    lines = [
        "# Performance Evaluation: PostgreSQL (`pgvector`) RAG vs. Live AWS Context",
        "",
        f"- **PostgreSQL Backend:** Local Docker `pgvector/pgvector:pg16` (HNSW cosine + GIN FTS, `{pg_runs}` runs/query)",
        f"- **AWS Context Backend:** Live `boto3.client('context')` (`agentContextId={agent_context_id}`, `region={region}`)",
        "",
        "## Overall Summary (All 12 Queries)",
        "",
        "| System | p50 (ms) | p95 (ms) | Source Recall | Keyword Coverage | Analytical Exact | Deprecated Doc Leaks |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for sys_name, metrics in summary["overall"].items():
        exact = f"{metrics['analytical_exact_pct']}%" if metrics["analytical_exact_pct"] is not None else "N/A"
        lines.append(
            f"| {sys_name} | {metrics['p50_ms']} | {metrics['p95_ms']} | "
            f"{metrics['avg_source_recall']}% | {metrics['avg_keyword_coverage']}% | "
            f"{exact} | {metrics['deprecated_leak_pct']}% |"
        )

    lines.extend(["", "## Breakdown by Query Bucket", ""])
    for bucket, sys_map in summary["by_bucket"].items():
        lines.append(f"### Bucket: `{bucket}`")
        lines.append("")
        lines.append("| System | p50 (ms) | p95 (ms) | Source Recall | Keyword Coverage | Analytical Exact | Deprecated Leaks |")
        lines.append("| :--- | ---: | ---: | ---: | ---: | ---: | ---: |")
        for sys_name, metrics in sys_map.items():
            exact = f"{metrics['analytical_exact_pct']}%" if metrics["analytical_exact_pct"] is not None else "N/A"
            lines.append(
                f"| {sys_name} | {metrics['p50_ms']} | {metrics['p95_ms']} | "
                f"{metrics['avg_source_recall']}% | {metrics['avg_keyword_coverage']}% | "
                f"{exact} | {metrics['deprecated_leak_pct']}% |"
            )
        lines.append("")

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate Postgres pgvector RAG vs Live AWS Context")
    parser.add_argument("--pg-runs", type=int, default=5, help="Timed runs per query for Postgres pgvector")
    parser.add_argument("--region", default=os.getenv("AWS_REGION", "us-east-1"))
    parser.add_argument("--context-id", default=os.getenv("AGENT_CONTEXT_ID", ""))
    args = parser.parse_args()

    if not args.context_id or args.context_id.startswith("ac-xxxx"):
        print(
            "Error: Live AGENT_CONTEXT_ID is required. Set AGENT_CONTEXT_ID in .env or pass --context-id <ac-...>",
            file=sys.stderr,
        )
        return 1

    data = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    queries = data["eval_queries"]

    conn = psycopg2.connect(DATABASE_URL)
    cur = conn.cursor()

    context_client = boto3.client(
        "context",
        region_name=args.region,
        config=Config(read_timeout=180, connect_timeout=15),
    )

    systems = {
        "Postgres pgvector (Vector)": (lambda q: pgvector_search(cur, q["query"]), args.pg_runs),
        "Postgres pgvector (Hybrid RRF)": (lambda q: pgvector_hybrid_search(cur, q["query"]), args.pg_runs),
        "AWS Context (Live API)": (lambda q: live_aws_context_query(context_client, args.context_id, q), 1),
    }

    # Warmup Postgres queries
    pgvector_search(cur, queries[0]["query"])
    pgvector_hybrid_search(cur, queries[0]["query"])

    raw_results: dict[str, list[dict]] = defaultdict(list)
    by_bucket: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))

    for sys_name, (fn, iterations) in systems.items():
        print(f"Running benchmark for: {sys_name}...")
        for q in queries:
            run_latencies = []
            last_res = None
            for _ in range(iterations):
                res = fn(q)
                run_latencies.append(res["latency_ms"])
                last_res = res

            last_res["latency_ms"] = statistics.median(run_latencies)
            scored = score_result(q, last_res)
            scored["query_id"] = q["id"]
            scored["bucket"] = q["bucket"]
            raw_results[sys_name].append(scored)
            by_bucket[q["bucket"]][sys_name].append(scored)

    summary = {
        "agent_context_id": args.context_id,
        "region": args.region,
        "pg_runs": args.pg_runs,
        "overall": {sys_name: aggregate_metrics(recs) for sys_name, recs in raw_results.items()},
        "by_bucket": {
            bucket: {sys_name: aggregate_metrics(recs) for sys_name, recs in sys_map.items()}
            for bucket, sys_map in by_bucket.items()
        },
        "details": dict(raw_results),
    }

    md_report = format_markdown_report(summary, args.context_id, args.region, args.pg_runs)
    RESULTS_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    RESULTS_MD.write_text(md_report, encoding="utf-8")

    print("\n" + md_report)
    cur.close()
    conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
