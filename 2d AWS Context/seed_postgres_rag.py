"""Seed local Docker PostgreSQL (pgvector) with sample RAG documents and structured tables.

Creates:
  - Extension: vector (pgvector)
  - Table: rag_documents (with 384-dim HNSW vector index + tsvector GIN index for hybrid search)
  - Table: customers
  - Table: orders

Usage:
  python seed_postgres_rag.py
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://raguser:ragpassword@localhost:5433/rag_eval",
)
EMBEDDING_DIM = 384
DATASET_PATH = Path(__file__).parent / "eval_dataset.json"


def local_embed(text: str, dim: int = EMBEDDING_DIM) -> list[float]:
    """Deterministic, zero-dependency 384-d unit vector embedding using word + bigram hashing.

    This avoids downloading large local models or requiring Bedrock credentials during
    offline Docker evaluation while preserving realistic cosine similarity behavior.
    """
    tokens = re.findall(r"[a-z0-9_]+", text.lower())
    features = list(tokens) + [f"{tokens[i]}_{tokens[i+1]}" for i in range(len(tokens) - 1)]
    vec = [0.0] * dim
    for feat in features:
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(digest[:4], "big") % dim
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[idx] += sign

    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]


def to_pgvector_literal(vec: list[float]) -> str:
    return "[" + ",".join(f"{v:.6f}" for v in vec) + "]"


def seed_database() -> None:
    data = json.loads(DATASET_PATH.read_text(encoding="utf-8"))

    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    cur = conn.cursor()

    cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")

    cur.execute("DROP TABLE IF EXISTS rag_documents;")
    cur.execute("DROP TABLE IF EXISTS orders;")
    cur.execute("DROP TABLE IF EXISTS customers;")

    cur.execute(
        f"""
        CREATE TABLE rag_documents (
            doc_id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            doc_type TEXT NOT NULL,
            status TEXT NOT NULL,
            content TEXT NOT NULL,
            embedding vector({EMBEDDING_DIM}) NOT NULL,
            tsv tsvector GENERATED ALWAYS AS (
                to_tsvector('english', title || ' ' || content)
            ) STORED
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE customers (
            customer_id TEXT PRIMARY KEY,
            company_name TEXT NOT NULL,
            segment TEXT NOT NULL,
            region TEXT NOT NULL,
            status TEXT NOT NULL,
            mrr_usd NUMERIC NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE orders (
            order_id TEXT PRIMARY KEY,
            customer_id TEXT REFERENCES customers(customer_id),
            quarter TEXT NOT NULL,
            gross_amount_usd NUMERIC NOT NULL,
            discount_usd NUMERIC NOT NULL,
            refund_usd NUMERIC NOT NULL,
            status TEXT NOT NULL
        );
        """
    )

    for doc in data["documents"]:
        vec = local_embed(f"{doc['title']} {doc['content']}")
        cur.execute(
            """
            INSERT INTO rag_documents (doc_id, title, doc_type, status, content, embedding)
            VALUES (%s, %s, %s, %s, %s, %s::vector);
            """,
            (
                doc["doc_id"],
                doc["title"],
                doc["doc_type"],
                doc["status"],
                doc["content"],
                to_pgvector_literal(vec),
            ),
        )

    cur.execute(
        "CREATE INDEX rag_documents_embedding_hnsw_idx ON rag_documents USING hnsw (embedding vector_cosine_ops);"
    )
    cur.execute("CREATE INDEX rag_documents_tsv_gin_idx ON rag_documents USING gin (tsv);")

    for c in data["customers"]:
        cur.execute(
            """
            INSERT INTO customers (customer_id, company_name, segment, region, status, mrr_usd)
            VALUES (%s, %s, %s, %s, %s, %s);
            """,
            (c["customer_id"], c["company_name"], c["segment"], c["region"], c["status"], c["mrr_usd"]),
        )

    for o in data["orders"]:
        cur.execute(
            """
            INSERT INTO orders (order_id, customer_id, quarter, gross_amount_usd, discount_usd, refund_usd, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s);
            """,
            (
                o["order_id"],
                o["customer_id"],
                o["quarter"],
                o["gross_amount_usd"],
                o["discount_usd"],
                o["refund_usd"],
                o["status"],
            ),
        )

    cur.execute("ANALYZE rag_documents;")
    cur.execute("ANALYZE customers;")
    cur.execute("ANALYZE orders;")

    print(
        f"Seeded PostgreSQL (pgvector) successfully: "
        f"{len(data['documents'])} RAG docs, {len(data['customers'])} customers, {len(data['orders'])} orders."
    )
    cur.close()
    conn.close()


if __name__ == "__main__":
    seed_database()
