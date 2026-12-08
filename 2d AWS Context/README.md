# 2d AWS Context — Provisioning, Strands Agents, AgentCore & Postgres `pgvector` Benchmark

Hands-on samples, an interactive class notebook, and a live benchmark suite for **AWS Context** covering:
1. **End-to-end provisioning** (`0_create_aws_context.py`): S3 bucket creation, sample data upload, AWS Glue Data Catalog table registration, IAM connection role setup, Connection creation, and Agent Context creation.
2. **Direct SDK primitives** (`1_boto3_context_primitives.py`): `list_agent_contexts`, `search_agent_context`, `traverse_agent_context`, and `agentic_retrieve`.
3. **Strands Agents + AWS Context MCP Server** (`2_strands_mcp_agent.py`): Connects to `https://context-mcp.<region>.api.aws/mcp` over Streamable HTTP with SigV4 (`context-mcp`), plus a `--mode boto3` `@tool` alternative.
4. **Bedrock AgentCore Runtime** (`3_agentcore_runtime_agent.py`): Serverless `BedrockAgentCoreApp` entrypoint ready for `agentcore launch`.
5. **Live Performance Comparison vs. PostgreSQL (`pgvector`) RAG** (`4_evaluate_performance.py`, `docker-compose.yml`, `seed_postgres_rag.py`, `aws_context_class_showcase.ipynb`, `ONE_PAGER_AWS_CONTEXT_VS_POSTGRES_RAG.md`): Benchmarks local Docker `pgvector` (Vector & Hybrid RRF) directly against live **AWS Context**.

---

## Architecture

```
User / Client
      │
      ▼
Strands Agent (local or Bedrock AgentCore Runtime)
      │
      ├──► MCP Streamable HTTP + AWS SigV4 (service: context-mcp)
      │         └─► https://context-mcp.<region>.api.aws/mcp
      │
      └──► Direct AWS SDK (service: context)
                └─► boto3.client("context")
                          │
                          ▼
               AWS Context (Live Agent Context)
          ┌───────────────┼───────────────┐
          ▼               ▼               ▼
   Glue Data Catalog   Bedrock KBs   SaaS / External
  (S3, Redshift, RDS) (Unstructured) (SharePoint, etc.)
```

---

## Subfolder Contents

### Provisioning & Agent Samples
| File | Description |
| :--- | :--- |
| `0_create_aws_context.py` | End-to-end CLI (`bootstrap`, `list`, `create-connection`, `create-context`, `delete-context`) that creates the S3 bucket, uploads sample CSVs & policy docs, registers Glue tables, sets up the `context.amazonaws.com` IAM role, and creates the Agent Context using `arn:aws:context:<region>::ontology/data` |
| `1_boto3_context_primitives.py` | Direct `boto3.client("context")` demo covering `list_agent_contexts`, `search_agent_context`, `traverse_agent_context`, and `agentic_retrieve` (with 180s read timeout) |
| `2_strands_mcp_agent.py` | Strands Agent supporting `--mode mcp` (AWS-managed Context MCP server, default) and `--mode boto3` (native `@tool` wrappers), with single-prompt and interactive REPL modes |
| `3_agentcore_runtime_agent.py` | Amazon Bedrock AgentCore Runtime (`BedrockAgentCoreApp`) entrypoint wrapping the Strands + AWS Context MCP agent |
| `sigv4_auth.py` | Reusable `httpx.Auth` SigV4 signer for the `context-mcp` remote MCP endpoint |

### Benchmark, Class Showcase & Analysis
| File | Description |
| :--- | :--- |
| `aws_context_class_showcase.ipynb` | Classroom-ready Jupyter notebook comparing Docker Postgres `pgvector` RAG vs. live AWS Context across 3 query buckets, plus provisioning and Strands MCP walkthroughs |
| `4_evaluate_performance.py` | Live benchmark harness comparing Postgres `pgvector` (Vector + Hybrid RRF) against live `boto3.client("context").agentic_retrieve` across 12 golden queries |
| `docker-compose.yml` | Local `pgvector/pgvector:pg16` container on port `5433` for the PostgreSQL RAG baseline |
| `seed_postgres_rag.py` | Seeds `rag_documents` (384-d HNSW vector index + GIN full-text index), `customers`, and `orders` in local Docker Postgres |
| `eval_dataset.json` | Shared sample dataset: 8 enterprise policy/metric docs (including a deprecated 2023 guide), 8 customers, 8 orders, and 12 golden evaluation queries |
| `ONE_PAGER_AWS_CONTEXT_VS_POSTGRES_RAG.md` | Executive one-pager summarizing architecture trade-offs, benchmark findings, and a decision framework |

### Configuration & Security
| File | Description |
| :--- | :--- |
| `iam_policy_example.json` | Least-privilege IAM policy template including the `aws:ViaAWSMCPService` condition key |
| `.env.example` | Environment variable template (`AWS_REGION`, `AGENT_CONTEXT_ID`, `BEDROCK_MODEL_ID`) |
| `requirements.txt` | Python dependencies (`boto3`, `botocore`, `httpx`, `mcp`, `strands-agents`, `bedrock-agentcore`, `python-dotenv`, `psycopg2-binary`) |
| `.gitignore` | Ignores `.venv/`, `.env`, `__pycache__/`, and generated `eval_results.*` files |

---

## Prerequisites

1. **AWS Context GA Region:** `us-east-1`, `us-west-2`, or `eu-west-1`.
2. **Latest `boto3` & `botocore`** (must include the `'context'` service model).
3. **AWS Credentials & IAM Permissions:** Attach permissions similar to `iam_policy_example.json` (plus S3, Glue, and IAM role creation permissions if running `0_create_aws_context.py bootstrap`).
4. **Docker** (only needed for the PostgreSQL `pgvector` comparison and class notebook).

---

## Setup

```bash
cd "2d AWS Context"
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade -r requirements.txt

cp .env.example .env
# Edit .env with your AWS_REGION and AGENT_CONTEXT_ID
```

---

## Usage

### 0. Provision an AWS Context (S3 + Glue + Connection + Agent Context)
```bash
python 0_create_aws_context.py bootstrap \
  --region us-east-1 \
  --name enterprise-demo-context

# List existing connections, ontologies, and agent contexts
python 0_create_aws_context.py list --region us-east-1
```

### 1. Direct `boto3` Context Primitives
```bash
python 1_boto3_context_primitives.py \
  --query "What tables and business rules define net revenue?"
```

### 2. Strands Agent via AWS Context MCP Server
```bash
# Single query via AWS-managed MCP server
python 2_strands_mcp_agent.py \
  --prompt "How is net revenue calculated across regions?"

# Interactive chat REPL
python 2_strands_mcp_agent.py

# Compare with direct boto3 @tool wrappers
python 2_strands_mcp_agent.py --mode boto3 \
  --prompt "Find tables related to customer orders"
```

### 3. Bedrock AgentCore Runtime
```bash
# Test locally on port 8080
python 3_agentcore_runtime_agent.py

curl -X POST http://localhost:8080/invocations \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Explain how active customers are defined in our context graph."}'

# Deploy to Bedrock AgentCore Runtime
agentcore configure -e 3_agentcore_runtime_agent.py
agentcore launch
```

### 4. Postgres `pgvector` vs. Live AWS Context Benchmark & Class Notebook
```bash
# Start local Docker pgvector container and seed sample data
docker compose up -d --wait
python seed_postgres_rag.py

# Run live benchmark (outputs eval_results.md and eval_results.json)
python 4_evaluate_performance.py \
  --region us-east-1 \
  --context-id ac-xxxxxxxxxxxxxxxx

# Launch the interactive class notebook
jupyter notebook aws_context_class_showcase.ipynb

# Tear down Docker container when done
docker compose down -v
```
