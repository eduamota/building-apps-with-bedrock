# One-Pager: AWS Context vs. PostgreSQL (`pgvector`) RAG

## Executive Summary
- **Different jobs, complementary strengths:** **PostgreSQL (`pgvector`) RAG** is a fast, low-cost retrieval store for unstructured documents, while **AWS Context** is a governed semantic & relationship graph designed for multi-step AI agents operating across structured databases and unstructured knowledge bases.
- **Benchmark takeaway:** On our 12-query enterprise benchmark, **Postgres `pgvector`** achieved **100% recall at 0.58 ms p50** on unstructured policy lookups, but suffered **75% deprecated-doc leaks** on lineage queries and **0% exact accuracy** on cross-system analytical KPIs. **AWS Context (Graph + Live SQL)** achieved **0% deprecated leaks**, **87.5% lineage recall**, and **100% analytical exact match**.
- **Recommended enterprise pattern:** Use **Aurora PostgreSQL (`pgvector`)** behind a **Bedrock Knowledge Base** for deep unstructured document search, and plug it into **AWS Context** so agents combine fast document retrieval with curated business definitions, graph lineage, and IAM-governed SQL.

---

## Architecture Comparison

| Dimension | PostgreSQL (`pgvector`) RAG | AWS Context |
| :--- | :--- | :--- |
| **Core Model** | Vector + full-text document chunks | Curated **Context Graph** (terms, metrics, schemas, edges) |
| **Data Movement** | ETL required (chunk, embed, sync) | **Zero-copy / in-place** over Glue, S3, RDS, Redshift, SaaS, KBs |
| **Structured SQL** | Custom Text-to-SQL required | Native schema lineage + governed `ExecuteSql` |
| **Governance & ACLs** | DIY Row-Level Security / metadata filters | **IAM / SigV4 identity-aware** + ChangeSet curation policies |
| **Agent Integration** | Custom API or self-hosted MCP server | AWS-managed MCP server (`context-mcp.<region>.api.aws/mcp`) + `boto3` |
| **Cost Profile** | Fixed DB instance + storage + embeddings | Free 1st-party AWS context graphs; **Agent Units** for agentic retrieval |

---

## Benchmark Setup
- **Environment:** Local Docker `pgvector/pgvector:pg16` (384-d HNSW cosine index + PostgreSQL `tsvector` GIN index for RRF hybrid search) + structured `customers` (8 rows) & `orders` (8 rows) tables.
- **Dataset:** 8 enterprise documents (including a **deprecated 2023 Net Revenue guide** alongside the **authoritative 2026 standard**) and **12 golden queries** across 3 buckets (4 queries each), timed over **10 iterations** after warmup.
- **Systems Tested:** (1) Postgres `pgvector` Vector-only, (2) Postgres `pgvector` Hybrid RRF, (3) AWS Context (local Context Graph traversal + live Postgres `ExecuteSql` simulation; live API latency noted below).

---

## Measured Results

### Overall (All 12 Queries)

| System | p50 (ms) | p95 (ms) | Source Recall | Keyword Coverage | Analytical Exact | Deprecated Leaks |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Postgres `pgvector` (Vector)** | 0.56 | 0.58 | 60.4% | 69.4% | 0.0% | 33.3% |
| **Postgres `pgvector` (Hybrid RRF)** | 0.68 | 0.71 | 60.4% | 69.4% | 0.0% | 33.3% |
| **AWS Context (Graph + Live SQL Sim)** | 0.02* | 0.38* | **83.3%** | **84.7%** | **100.0%** | **0.0%** |

### Breakdown by Query Bucket

| Query Bucket (4 queries each) | Postgres `pgvector` (Vector / Hybrid) | AWS Context (Graph + Live SQL Sim) | Winner & Why |
| :--- | :--- | :--- | :--- |
| **1. Unstructured Fact Lookup** *(SLA, refund window, retention, onboarding)* | **100% Recall**, **100% Keywords**, 0.58–0.70 ms p50 | 75.0% Recall, 62.5% Keywords | **Postgres `pgvector`** — full-text chunk retrieval excels at direct document Q&A |
| **2. Semantic & Lineage Discovery** *(metric formulas, table joins, governing policy)* | 50.0% Recall, **75.0% Deprecated Leaks** | **87.5% Recall**, **91.7% Keywords**, **0% Leaks** | **AWS Context** — curated nodes block deprecated docs; 1-hop edges surface linked tables |
| **3. Cross-System Analytical KPIs** *(Q3 Net Revenue, refunds, active enterprise count)* | 31.2% Recall, **0.0% Exact Match**, 25% Leaks | **87.5% Recall**, **100% Exact Match**, **0% Leaks** | **AWS Context** — resolves curated rules + executes SQL (`$220k`, `$405k`, `4`, `$75k`) |

> **\*Live Latency Caveat:** Simulated graph traversal runs in-process (~0.02–0.38 ms). Against the **live AWS Context service**, expect **~200–800 ms** per `SearchAgentContext` / `TraverseAgentContext` API call and **~3–30 s+** for managed multi-hop `AgenticRetrieve` (network + model inference). Postgres `pgvector` remains 10–100x faster for simple single-hop lookups.

---

## Decision Guide

- **Choose Postgres (`pgvector`) RAG** when your workload is primarily **unstructured document Q&A**, requires **sub-100 ms retrieval**, predictable fixed infrastructure cost, or portability outside AWS.
- **Choose AWS Context** when **multiple AI agents** need a **shared, governed source of truth** spanning structured databases and business policies, with **zero-copy integration**, **IAM-enforced permissions**, and **auditable citations**.
- **Combine Both (Best Practice):** Host deep unstructured corpora in **Aurora PostgreSQL (`pgvector`) + Bedrock Knowledge Bases** and connect that Knowledge Base into **AWS Context** so agents get both low-latency document search and authoritative cross-system reasoning.

---

*Reproduce or run against a live `AGENT_CONTEXT_ID` via `4_evaluate_performance.py` in `2d AWS Context/`.*
