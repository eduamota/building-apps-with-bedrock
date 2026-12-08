# Building Apps with Amazon Bedrock

A comprehensive guide to building production-ready AI applications using Amazon Bedrock, featuring hands-on notebooks, agent frameworks, and deployment patterns.

## 📚 Project Structure

```
building-apps-with-bedrock/
│
├── 1 Intro_to_Bedrock_Presentation/   # Presentation slides
│   ├── Module-1-GenAI-on-AWS.pdf
│   ├── Module-2-Getting-to-Know-Amazon-Bedrock.pdf
│   ├── Module-3-RAG-on-Bedrock.pdf
│   ├── Module-4-Agents-on-Amazon-Bedrock.pdf
│   ├── Module-5-LLM-Security-and-Observability-on-Bedrock.pdf
│   └── Module-6-Cost-Optimization.pdf
│
├── 1a Basic Bedrock/                   # Foundation concepts
│   ├── 1-bedrock_intro.ipynb
│   ├── 2-image_generation.ipynb
│   ├── 3-video_generation.ipynb
│   └── 4-inference_profiles.ipynb
│
├── 1b Async Pipeline/                  # Serverless async workflows
│   ├── async_pipeline_setup.ipynb
│   └── setup_infrastructure.py
│
├── 1c Research Agent/                  # Research agent with Bedrock & summaries
│   ├── research_agent_demo.ipynb
│   ├── research_org.py
│   ├── setup_research_agent.py
│   └── README.md
│
├── 1d Multi-Agent Orchestrator/        # End-to-end multi-agent orchestrator + UI
│   ├── 01_setup_subagents.py ... 08_setup_apikey.py
│   ├── site/                           # Web frontend
│   ├── diagrams/                       # Architecture diagrams
│   └── README.md
│
├── 2 RAG_in_AWS/                       # Section header
│
├── 2a Bedrock RAG/                     # RAG implementations & patterns
│   ├── Demo-Basic-RAG/                 # Fully managed RAG with Aurora
│   ├── Demo-S3-Vectors/                # Cost-effective S3 native vectors
│   ├── Demo-Hybrid-Search/             # Vector + keyword search fusion
│   ├── Demo-Reranking-Pipeline/        # Two-stage retrieval with re-ranking
│   ├── Demo-Multi-Collection/          # Enterprise multi-collection RAG
│   ├── Demo-Chunking-Strategies/       # Document chunking optimization
│   ├── Demo-RAGAS-Evaluation/          # RAG evaluation metrics
│   ├── Demo-Agentic-Patterns/          # CRAG & Self-RAG agentic retrieval
│   ├── Demo-Bedrock-Flows/             # Visual Bedrock Flows RAG pipelines
│   ├── Demo-Multi-Agent-RAG/           # Multi-agent RAG orchestration
│   ├── Demo-Prompt-Management/         # Versioned Bedrock Prompt Management
│   ├── Demo-Red-Teaming/               # Adversarial RAG security testing
│   ├── Demo-Text-to-SQL/               # Structured Text-to-SQL over databases
│   ├── embedding_comparison_demo.ipynb # Embedding model comparison
│   └── vector_database_cost_comparison.ipynb
│
├── 2b S3VectorsApp/                    # Complete RAG application (CDK)
│   ├── lambda/                         # Lambda function code
│   ├── s3vectors_app/                  # CDK infrastructure
│   ├── streamlit_app.py                # Chat UI
│   ├── app.py                          # CDK app entry point
│   └── README.md                       # Deployment guide
│
├── 2c Sample Architectures/            # Reference architecture diagrams
│   ├── async-pipeline-architecture.png
│   └── f1-pit-wall-architecture.png
│
├── 2d AWS Context/                     # AWS Context (Context Graph, MCP & Benchmark)
│   ├── 0_create_aws_context.py         # End-to-end bootstrap (S3, Glue, IAM, StartTask)
│   ├── 1_boto3_context_primitives.py   # Search, Traverse, and AgenticRetrieve SDK demo
│   ├── 2_strands_mcp_agent.py          # Strands Agent + AWS Context MCP server (SigV4)
│   ├── 3_agentcore_runtime_agent.py    # Bedrock AgentCore Runtime entrypoint
│   ├── 4_evaluate_performance.py       # Live AWS Context vs. Postgres pgvector benchmark
│   ├── aws_context_class_showcase.ipynb # Interactive classroom showcase notebook
│   ├── ONE_PAGER_AWS_CONTEXT_VS_POSTGRES_RAG.md # Executive comparison one-pager
│   ├── docker-compose.yml              # Local pgvector/pgvector:pg16 RAG baseline
│   ├── seed_postgres_rag.py            # Postgres pgvector + sample tables seeder
│   ├── eval_dataset.json               # Shared golden dataset & 12 evaluation queries
│   ├── sigv4_auth.py                   # Reusable httpx SigV4 signer (context-mcp)
│   ├── iam_policy_example.json         # Least-privilege IAM policy (aws:ViaAWSMCPService)
│   └── README.md                       # Setup & usage guide
│
├── 3 Agents_in_AWS/                    # Section header
│
├── 3a Bedrock_Agents/                  # Agent development & deployment
│   ├── 1-basic_agent_setup.ipynb
│   ├── 2-agent_with_knowledge_base.ipynb
│   ├── 3-multi_agent_collaboration.ipynb
│   ├── 4-strands_with_agentcore.ipynb
│   ├── 5-knowledge_base_s3_vectors.ipynb
│   ├── 6-strands_agent_kb_agentcore.ipynb
│   ├── 7-bedrock_guardrails.ipynb
│   └── 8-strands_guardrails_kb_agentcore.ipynb
│
├── 3b Agentcore/                       # AgentCore hands-on exercises
│   ├── 1-calculator_agent.ipynb
│   ├── 1a-deploy_agentcore.ipynb
│   ├── 2-demo_tools.ipynb
│   ├── 3-demo-agents_as_tools.ipynb
│   ├── 4-demo-graph_architecture.ipynb
│   ├── 5-error_handling_session_exercise.ipynb
│   ├── 6-agentcore_memory_demo.ipynb
│   ├── 7-agentcore_policy.ipynb
│   ├── 8-agentcore_gateway.ipynb
│   ├── 9-swarm_pattern.ipynb
│   ├── 10-agentcore_evaluations.ipynb
│   ├── 11-agentcore_observability.ipynb
│   ├── 12-agentcore_harness.ipynb
│   ├── calculatorAgent/                # Deployable AgentCore project
│   └── exerciseA/                      # Practice exercises
│
├── 3c Application/                     # Heavy Machinery Assistant (Full Stack)
│   ├── terraform/                      # Infrastructure as Code
│   │   ├── 01_storage_stack/           # VPC, Aurora, S3
│   │   ├── 02_bedrock_rag_stack/       # Knowledge Base
│   │   └── modules/                    # Reusable modules
│   ├── pre-requisites/
│   │   ├── documents/spec-sheets/      # Equipment specifications
│   │   └── postgres_data/              # Database initialization
│   ├── rag_app/                        # RAG Streamlit app
│   ├── agent_app/                      # Agent Streamlit app
│   ├── python_sdk/                     # SDK-based deployment
│   └── README.md                       # Full deployment guide
│
├── 3d Lambda/                          # Strands Agent Lambda deployment
│   ├── agent_handler.py                # Lambda handler with Strands
│   ├── deploy.sh                       # Automated deployment script
│   ├── requirements.txt
│   └── README.md                       # Deployment guide
│
├── 4-f1-pit-wall/                      # F1 Pit Wall capstone (CDK + Agent + KB + UI)
│   ├── agent/                          # Bedrock / Strands race strategy agent
│   ├── cdk/                            # AWS CDK infrastructure
│   ├── knowledge-base/                 # Telemetry & regulation knowledge base
│   ├── frontend/                       # Interactive web frontend
│   └── README.md                       # Deployment guide
│
├── Sample_UI_for/                      # Interactive demo interface
│   ├── app.py                          # Streamlit application
│   ├── requirements.txt
│   └── README.md
│
├── AGENTCORE_SUMMARY.md                # AgentCore platform guide
├── STRANDS_AGENTS_SUMMARY.md           # Strands framework guide
└── BEDROCK_KB_S3_VECTORS_SUMMARY.md    # Knowledge Base + S3 Vectors guide
```

## 🚀 Quick Start

### Prerequisites

```bash
# Install required packages
pip install boto3 strands-agents strands-agents-tools bedrock-agentcore bedrock-agentcore-starter-toolkit

# Configure AWS credentials
aws configure
```

### 🎨 Interactive Demo UI

Launch the Streamlit interface to explore all capabilities:

```bash
cd Sample_UI_for
pip install -r requirements.txt
streamlit run app.py
```

**Features:**
- 💬 Chat with Bedrock models (Nova, Claude)
- 📚 Knowledge Base RAG with equipment specs
- 🛡️ Test guardrails in real-time
- 🎨 Generate images with Nova Canvas
- 🎬 Create videos with Nova Reel

Open `http://localhost:8501` in your browser to start exploring!

### Learning Path

#### 1️⃣ **Foundations** (`1a Basic Bedrock/`)
Start here to understand core Bedrock capabilities:
- **Bedrock Intro** - Models, APIs, basic usage
- **Image Generation** - Nova Canvas for images
- **Video Generation** - Nova Reel for videos
- **Inference Profiles** - System vs Application profiles

#### 2️⃣ **Async Workflows** (`1b Async Pipeline/`)
Build serverless async pipelines:
- API Gateway + Step Functions + Lambda
- Image-to-video generation pipeline
- Status tracking and S3 artifact storage

#### 3️⃣ **Agent Development** (`3a Bedrock_Agents/` + `3b Agentcore/`)
Progress through agent complexity:

**Basic Agents (`3a Bedrock_Agents/`):**
- Traditional Bedrock Agents with action groups
- Knowledge Base integration
- Multi-agent collaboration patterns

**Advanced Agents (`3a Bedrock_Agents/`):**
- Strands framework with AgentCore deployment
- Knowledge Base with S3 Vectors (90% cost savings)
- Guardrails for content safety
- Production-ready secure agents

**Hands-on AgentCore Exercises (`3b Agentcore/`):**
- `1-calculator_agent.ipynb` - Basic agent with tools
- `1a-deploy_agentcore.ipynb` - AgentCore deployment
- `2-demo_tools.ipynb` - Tool creation patterns
- `3-demo-agents_as_tools.ipynb` - Multi-agent patterns
- `4-demo-graph_architecture.ipynb` - Graph-based workflows
- `5-error_handling_session_exercise.ipynb` - Error handling
- `6-agentcore_memory_demo.ipynb` - Memory configuration
- `7-agentcore_policy.ipynb` - Cedar/IAM policy enforcement
- `8-agentcore_gateway.ipynb` - Managed tool & MCP gateway
- `9-swarm_pattern.ipynb` - Multi-agent swarm collaboration
- `10-agentcore_evaluations.ipynb` - Automated agent evaluations
- `11-agentcore_observability.ipynb` - Tracing & observability
- `12-agentcore_harness.ipynb` - End-to-end test harness

#### 4️⃣ **RAG & Enterprise Context** (`2a Bedrock RAG/` + `2d AWS Context/`)
Comprehensive retrieval patterns from vector RAG to curated enterprise context graphs:

**Foundation & Advanced RAG (`2a Bedrock RAG/`):**
- Basic RAG with Bedrock Knowledge Bases & S3 Vectors (90% cost reduction)
- Hybrid search, two-stage re-ranking, multi-collection routing, and chunking strategies
- Agentic RAG (`Demo-Agentic-Patterns/`, `Demo-Multi-Agent-RAG/`), Text-to-SQL (`Demo-Text-to-SQL/`), Bedrock Flows (`Demo-Bedrock-Flows/`), Prompt Management, Red Teaming, and RAGAS Evaluation
- Embedding & vector database cost comparison notebooks

**AWS Context (`2d AWS Context/`):**
- End-to-end provisioning CLI (`0_create_aws_context.py`) creating S3 bucket, uploading sample data, registering Glue tables, and ingesting a curated Data Dictionary via `StartTask`
- Direct `boto3.client("context")` primitives (`SearchAgentContext`, `TraverseAgentContext`, `AgenticRetrieve`)
- Strands Agent connected to the AWS-managed Context MCP server (`https://context-mcp.<region>.api.aws/mcp`) with SigV4 (`context-mcp`) and Bedrock AgentCore Runtime entrypoint
- Live performance benchmark & classroom Jupyter notebook (`aws_context_class_showcase.ipynb`) comparing **AWS Context** vs. local Docker **PostgreSQL (`pgvector`) RAG**, plus an executive one-pager (`ONE_PAGER_AWS_CONTEXT_VS_POSTGRES_RAG.md`)

#### 5️⃣ **Production & Capstone Applications**

**`1c Research Agent/` & `1d Multi-Agent Orchestrator/`** - Multi-agent research & orchestration apps with API Gateway, Gateway tools, and web UI.

**`4-f1-pit-wall/`** - Full-stack Formula 1 Pit Wall race-strategy assistant (CDK + Agent + Knowledge Base + Web Frontend).

**`2b S3VectorsApp/`** - Complete serverless RAG application:
- API Gateway with authentication
- Lambda-based vector operations
- Streamlit chat interface
- CDK infrastructure as code
- Production security practices

**`3d Lambda/`** - Strands Agent Lambda deployment:
- Deploy Strands agents to AWS Lambda
- Public Function URL for testing
- Official Strands Lambda layers
- Automated deployment script
- Tool integration examples

**`3c Application/`** - Heavy Machinery Assistant (Full Stack):
- Multi-AZ VPC with Aurora Serverless v2
- Bedrock Knowledge Base with pgvector
- Terraform infrastructure as code
- RAG and Agent Streamlit applications
- Equipment specification database

## 📖 Key Concepts

### Amazon Bedrock AgentCore

**What:** Serverless platform for deploying AI agents at scale  
**Why:** Zero infrastructure, built-in memory, observability, security  
**When:** Production deployments requiring scale and reliability

**Key Features:**
- Runtime: Serverless agent execution
- Memory: Persistent conversation history (short-term & long-term with fact extraction)
- Gateway: Transform APIs into tools
- Browser: Cloud-based automation
- Code Interpreter: Secure code execution
- Identity: Authentication & access control
- Observability: Real-time monitoring
- Policy: Security controls
- Evaluation: Continuous quality inspection

**Deployment Modes:**

| Mode | Command | Use Case |
|------|---------|----------|
| Direct Code Deploy (Default) | `agentcore deploy` | Most use cases - no Docker needed |
| Local Development | `agentcore deploy --local` | Rapid iteration, debugging |
| Local Build + Cloud | `agentcore deploy --local-build` | Custom build needs |

**Memory Options:**
- Short-term memory (STM) only - available immediately
- Short-term + Long-term memory (LTM) - auto fact extraction (2-5 min to provision)
- No memory - use `--disable-memory` flag

📄 See [AGENTCORE_SUMMARY.md](AGENTCORE_SUMMARY.md) for details

**What:** Open-source, lightweight Python SDK for building AI agents  
**Why:** Model-driven approach, framework-agnostic, minimal code  
**When:** Rapid agent development with any LLM provider

**Key Features:**
- Model-agnostic (Bedrock, OpenAI, Anthropic, Ollama, Gemini, LiteLLM, custom)
- Multi-agent patterns (Agents as Tools, Swarm, Graph, Workflow)
- Native MCP (Model Context Protocol) support
- Hot reloading for rapid development
- Bidirectional streaming for voice/audio (experimental)
- OpenTelemetry observability integration

**Supported Models:**

| Provider | Model IDs |
|----------|-----------|
| Amazon Bedrock | `us.amazon.nova-pro-v1:0`, `us.amazon.nova-lite-v1:0`, etc. |
| Anthropic | `claude-3-5-sonnet-20241022` |
| OpenAI | `gpt-4`, `gpt-realtime` |
| Google | `gemini-2.5-flash` |
| Ollama | `llama3`, any local model |

📄 See [STRANDS_AGENTS_SUMMARY.md](STRANDS_AGENTS_SUMMARY.md) for details

**What:** Cost-effective RAG with native S3 vector storage  
**Why:** 90% cost reduction vs traditional vector databases  
**When:** Large-scale knowledge bases with subsecond latency tolerance

**Key Features:**
- Native S3 vector storage (no separate DB)
- Subsecond query performance
- Tens of millions of vectors per index
- Rich metadata filtering
- Fully managed, serverless
- SSE-S3 encryption by default

**Limitations:**
- Semantic search only (no hybrid search yet)
- Subsecond latency (not millisecond)
- Index immutable after creation (dimension, distance metric)
- Currently in Preview status

📄 See [BEDROCK_KB_S3_VECTORS_SUMMARY.md](BEDROCK_KB_S3_VECTORS_SUMMARY.md) for details

**What:** Deploy Strands agents to AWS Lambda with public Function URLs  
**Why:** Serverless, pay-per-use, no infrastructure management  
**When:** Simple agent deployments without persistent memory needs

**Key Features:**
- Official Strands Lambda layers (Python 3.10-3.13, x86_64/aarch64)
- Public Function URL for direct HTTP access
- Automated deployment via `deploy.sh`
- Configurable timeout (up to 900s) and memory

**Layer ARN (us-east-1):**
```
arn:aws:lambda:us-east-1:856699698935:layer:strands-agents-py3_12-x86_64:1
```

📄 See [`3d Lambda/README.md`](3d%20Lambda/README.md) for details

### AWS Context

**What:** Managed enterprise context-graph service giving AI agents a shared, IAM-governed understanding of business definitions, metrics, schemas, and policies  
**Why:** Zero-copy integration across Glue Data Catalog, S3, Redshift, RDS, Bedrock Knowledge Bases, and SaaS sources with ChangeSet curation, graph traversal, and auditable citations  
**When:** Multi-agent enterprise analytics, schema lineage, and cross-system reasoning where flat vector RAG alone struggles

**Key Features:**
- **AWS-Managed MCP Server:** `https://context-mcp.<region>.api.aws/mcp` (Streamable HTTP + SigV4 `context-mcp`)
- **SDK Primitives (`boto3.client("context")`):** `SearchAgentContext`, `TraverseAgentContext`, `AgenticRetrieve`, `StartTask` (`IMPORT_DATA_DICTIONARY`), `CreateChangeSet`
- **Built-in & Custom Ontologies:** AWS-managed Data ontology (`arn:aws:context:<region>::ontology/data`) for structured catalogs; custom OWL/Turtle ontologies for Bedrock Knowledge Bases
- **Security:** Identity-aware IAM/SigV4 access + `aws:ViaAWSMCPService` condition key

📄 See [`2d AWS Context/README.md`](2d%20AWS%20Context/README.md) and [`2d AWS Context/ONE_PAGER_AWS_CONTEXT_VS_POSTGRES_RAG.md`](2d%20AWS%20Context/ONE_PAGER_AWS_CONTEXT_VS_POSTGRES_RAG.md) for details

## 🎯 Use Case Guides

### Building a Secure RAG Agent

**Goal:** Production-ready agent with knowledge base and content safety

**Steps:**
1. Run `3a Bedrock_Agents/5-knowledge_base_s3_vectors.ipynb` - Create KB with equipment specs
2. Run `3a Bedrock_Agents/7-bedrock_guardrails.ipynb` - Set up content filters
3. Run `3a Bedrock_Agents/8-strands_guardrails_kb_agentcore.ipynb` - Deploy secure agent

**Result:** Agent with RAG, guardrails, deployed to AgentCore

### Deploying Strands Agent to Lambda

**Goal:** Serverless agent deployment with public Function URL

**Steps:**
1. Navigate to `3d Lambda/` folder
2. Customize `agent_handler.py` with your agent logic
3. Run `./deploy.sh` to deploy
4. Test with curl or AWS CLI

**Result:** Production-ready Lambda function with Strands agent

### Building a Full-Stack Heavy Machinery Assistant

**Goal:** Complete GenAI application with database, RAG, and agents

**Steps:**
1. Navigate to `3c Application/` folder
2. Deploy storage stack: `cd terraform/01_storage_stack && terraform apply`
3. Initialize Aurora database with equipment data
4. Upload spec sheets to S3
5. Deploy Bedrock stack: `cd terraform/02_bedrock_rag_stack && terraform apply`
6. Sync Knowledge Base
7. Launch RAG app: `cd rag_app && streamlit run app.py`
8. Launch Agent app: `cd agent_app && streamlit run app.py`

**Result:** Full-stack application with VPC, Aurora, S3, Bedrock KB, and interactive UIs

### Multi-Agent Collaboration

**Goal:** Specialized agents working together

**Steps:**
1. Run `3a Bedrock_Agents/3-multi_agent_collaboration.ipynb` - Learn patterns
2. Run `3a Bedrock_Agents/4-strands_with_agentcore.ipynb` - Deploy with Strands
3. Choose pattern: Agents as Tools, Swarm, Graph, or Workflow

**Result:** Coordinated multi-agent system

### Building a Production RAG Application

**Goal:** Complete serverless RAG app with authentication and UI

**Steps:**
1. Navigate to `2b S3VectorsApp/` folder
2. Follow deployment guide in README
3. Deploy with CDK: `cdk deploy`
4. Get API key and test endpoints
5. Launch Streamlit UI for chat interface

**Result:** Production-ready RAG application with API Gateway, Lambda, and chat UI

### Grounding Agents with AWS Context

**Goal:** Build and benchmark an enterprise Context Graph over S3/Glue with Strands MCP and AgentCore

**Steps:**
1. Navigate to `2d AWS Context/` and install latest `boto3` / `botocore`
2. Bootstrap S3, Glue tables, IAM role, Connection, and Agent Context: `python 0_create_aws_context.py bootstrap --region us-east-1 --name enterprise-demo-context`
3. Ingest the curated Data Dictionary: `python 0_create_aws_context.py ingest --region us-east-1 --context-id <ac-id>`
4. Query via Strands + AWS Context MCP server: `python 2_strands_mcp_agent.py`
5. Compare live AWS Context vs. local Docker Postgres `pgvector` in `aws_context_class_showcase.ipynb` or `4_evaluate_performance.py`

**Result:** Live AWS Context graph with typed metrics, concepts, verified SQL, and side-by-side RAG benchmark

### Advanced RAG Patterns

**Goal:** Master comprehensive RAG implementations and optimizations

**Steps:**
1. **Foundation**: `2a Bedrock RAG/Demo-Basic-RAG/` - Fully managed Bedrock KB
2. **Cost Optimization**: `2a Bedrock RAG/Demo-S3-Vectors/` - 90% cost reduction
3. **Search Enhancement**: `2a Bedrock RAG/Demo-Hybrid-Search/` - Vector + keyword fusion
4. **Quality Improvement**: `2a Bedrock RAG/Demo-Reranking-Pipeline/` - Two-stage retrieval
5. **Enterprise Scale**: `2a Bedrock RAG/Demo-Multi-Collection/` - Multi-index routing
6. **Agentic & Multi-Agent RAG**: `2a Bedrock RAG/Demo-Agentic-Patterns/`, `Demo-Multi-Agent-RAG/`, `Demo-Text-to-SQL/`
7. **Optimization & Governance**: `2a Bedrock RAG/Demo-Chunking-Strategies/`, `Demo-Prompt-Management/`, `Demo-Red-Teaming/`
8. **Evaluation & Model Selection**: `2a Bedrock RAG/Demo-RAGAS-Evaluation/` & `embedding_comparison_demo.ipynb`

**Result:** Complete RAG expertise from basic to production-grade implementations

### Async Media Generation

**Goal:** Serverless image-to-video pipeline

**Steps:**
1. Run `1b Async Pipeline/async_pipeline_setup.ipynb` - Provision infrastructure
2. Test with API Gateway endpoints
3. Monitor with CloudWatch

**Result:** Scalable async generation pipeline

## 🛠️ Common Patterns

### Pattern 1: Simple Agent with Tools

```python
from strands import Agent, tool

@tool
def search_docs(query: str) -> str:
    """Search documentation."""
    # Your implementation
    return results

agent = Agent(tools=[search_docs])
response = agent("Find information about X")
```

### Pattern 2: Agent with Knowledge Base

```python
@tool
def search_kb(query: str) -> str:
    """Search knowledge base."""
    response = bedrock_runtime.retrieve_and_generate(
        input={'text': query},
        retrieveAndGenerateConfiguration={
            'type': 'KNOWLEDGE_BASE',
            'knowledgeBaseConfiguration': {
                'knowledgeBaseId': KB_ID,
                'modelArn': MODEL_ARN
            }
        }
    )
    return response['output']['text']

agent = Agent(tools=[search_kb])
```

### Pattern 3: Agent with Guardrails

```python
response = bedrock_runtime.retrieve_and_generate(
    input={'text': query},
    retrieveAndGenerateConfiguration={
        'knowledgeBaseConfiguration': {
            'generationConfiguration': {
                'guardrailConfiguration': {
                    'guardrailId': GUARDRAIL_ID,
                    'guardrailVersion': VERSION
                }
            }
        }
    }
)
```

### Pattern 4: Deploy to AgentCore

```python
from bedrock_agentcore import BedrockAgentCoreApp

app = BedrockAgentCoreApp()

@app.entrypoint
def invoke(payload):
    prompt = payload.get("prompt")
    response = agent(prompt)
    return {"result": str(response)}

if __name__ == "__main__":
    app.run()
```

Then deploy:
```bash
agentcore configure -e agent.py -r us-east-1
agentcore deploy
agentcore invoke '{"prompt": "Hello"}'
```

**Test in UI:**
1. Copy Agent ARN from deployment output
2. Launch Streamlit UI: `cd Sample_UI_for && streamlit run app.py`
3. Select "🤖 Equipment Agent" or "🔒 Secure Agent"
4. Paste Agent ARN and start chatting

### Pattern 5: Deploy to Lambda

```python
from strands import Agent
from strands.models import BedrockModel

SYSTEM_PROMPT = "You are a helpful assistant."

def handler(event, _context):
    agent = Agent(
        system_prompt=SYSTEM_PROMPT,
        model=BedrockModel(model_id="us.amazon.nova-micro-v1:0", region="us-east-1")
    )
    
    prompt = event.get("prompt", "Hello!")
    response = agent(prompt)
    
    return {"response": str(response)}
```

Deploy with:
```bash
cd "3d Lambda"
./deploy.sh
```

### Pattern 6: RAG with S3 Vectors

```python
import boto3

bedrock_runtime = boto3.client('bedrock-agent-runtime')

# Retrieve and generate
response = bedrock_runtime.retrieve_and_generate(
    input={'text': 'What is machine learning?'},
    retrieveAndGenerateConfiguration={
        'type': 'KNOWLEDGE_BASE',
        'knowledgeBaseConfiguration': {
            'knowledgeBaseId': KB_ID,
            'modelArn': 'arn:aws:bedrock:us-east-1::foundation-model/amazon.nova-pro-v1:0',
            'retrievalConfiguration': {
                'vectorSearchConfiguration': {
                    'numberOfResults': 5
                }
            }
        }
    }
)

print(response['output']['text'])
```

## 📊 Cost Optimization

### S3 Vectors vs Traditional Vector DBs

| Aspect | S3 Vectors | OpenSearch Serverless | Savings |
|--------|------------|----------------------|---------|
| Storage | ~$0.023/GB/month | ~$0.24/OCU-hour | **90%** |
| Queries | ~$0.40/million | Included in OCU | **90%** |
| Upload | ~$0.40/million | Included in OCU | **90%** |

### Model Selection

| Model | Use Case | Cost | Speed |
|-------|----------|------|-------|
| Nova Micro | Simple tasks | Lowest | Fastest (200+ tokens/sec) |
| Nova Lite | General purpose | Low | Fast |
| Nova Pro | Complex reasoning | Medium | Moderate |
| Claude Sonnet | Advanced tasks | Higher | Moderate |

### Application Cost Estimates

| Deployment | Estimated Monthly Cost |
|------------|----------------------|
| Lambda (pay-per-use) | Near $0 for low traffic |
| AgentCore | Pay per invocation + compute |
| S3VectorsApp (CDK) | Minimal - serverless |
| Application (Terraform) | ~$50-100/month (dev) |

**Application stack breakdown:**
- Aurora Serverless v2: ~$0.12/hr when active (0.5-1 ACU)
- Bedrock Knowledge Base: Pay per query
- Nova Models: Pay per token (Micro < Lite < Pro)
- NAT Gateway: ~$0.045/hr + data transfer

## 🔒 Security Best Practices

1. **Use Guardrails** - Content filtering, PII redaction, topic blocking
2. **IAM Policies** - Least privilege access
3. **Application Profiles** - Separate cost tracking and quotas
4. **VPC Endpoints** - Private connectivity
5. **Encryption** - KMS for sensitive data, SSE-S3 for S3 Vectors
6. **Monitoring** - CloudWatch logs and metrics
7. **Secrets Manager** - Store database credentials (never hardcode)
8. **API Key Auth** - Protect API Gateway endpoints
9. **Rate Limiting** - Usage plans to prevent overuse (e.g., 100 req/sec, 10K req/day)
10. **Prompt Validation** - Validate inputs before sending to models

## 🎨 Interactive Demo UI

### Quick Demo

The included Streamlit UI provides an interactive way to explore all Bedrock capabilities:

```bash
cd Sample_UI_for
streamlit run app.py
```

### Available Demos

| Demo | Description | Requirements |
|------|-------------|--------------|
| 💬 **Chat** | Conversation with models | None |
| 📚 **RAG** | Knowledge Base queries | Run notebook 5 in `3a Bedrock_Agents/` |
| 🛡️ **Guardrails** | Content safety testing | Run notebook 7 in `3a Bedrock_Agents/` |
| 🤖 **Equipment Agent** | Agent with KB integration | Deploy notebook 6 to AgentCore |
| 🔒 **Secure Agent** | Agent with Guardrails + KB | Deploy notebook 8 to AgentCore |
| 🎨 **Images** | Generate with Nova Canvas | None |
| 🎬 **Videos** | Generate with Nova Reel | None |

### Features

- **Auto-Configuration** - Loads KB and guardrail configs automatically
- **Chat History** - Maintains conversation context
- **Source Citations** - Shows RAG sources and confidence
- **Real-time Blocking** - See guardrails in action
- **Media Download** - Save generated images and videos

## 🚢 Deployment Options

### Interactive UI
```bash
cd Sample_UI_for
streamlit run app.py  # Runs on localhost:8501
```

### Local Development
```bash
python agent.py  # Runs on localhost:8080
```

### AgentCore (Recommended)
```bash
agentcore configure -e agent.py
agentcore deploy
```

### Lambda + Function URL
```bash
cd "3d Lambda"
./deploy.sh
# Returns public Function URL for testing
```

### Lambda + API Gateway
Use notebooks in `1b Async Pipeline/` folder

### Full Stack (Terraform)
```bash
cd "3c Application/terraform/01_storage_stack" && terraform apply
cd ../02_bedrock_rag_stack && terraform apply
```

### CDK (S3VectorsApp)
```bash
cd "2b S3VectorsApp"
cdk bootstrap && cdk deploy
```

### ECS/EKS
Container-based deployment (not covered in this repo)

## 📈 Monitoring & Observability

### CloudWatch Integration
- Agent logs: `/aws/bedrock-agentcore/runtimes/{agent-id}`
- Knowledge Base logs: Configure during KB creation
- Lambda logs: Automatic

### AgentCore Observability
```bash
# Enable in agent configuration
agentcore configure --enable-observability
```

### Metrics to Track
- Invocation count
- Latency (p50, p99)
- Error rate
- Token usage
- Cost per request

## 🤝 Contributing

This is a learning repository. Feel free to:
- Add new notebooks
- Improve existing examples
- Share use cases
- Report issues

## 📚 Additional Resources

### AWS Documentation
- [Amazon Bedrock](https://docs.aws.amazon.com/bedrock/)
- [Bedrock AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/)
- [S3 Vectors](https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-vectors.html)
- [AWS Lambda](https://docs.aws.amazon.com/lambda/)
- [Bedrock Knowledge Bases](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base.html)

### Frameworks & SDKs
- [Strands Agents](https://strandsagents.com)
- [Strands SDK GitHub](https://github.com/strands-agents/sdk-python)
- [Strands Tools GitHub](https://github.com/strands-agents/tools)
- [AgentCore SDK GitHub](https://github.com/aws/bedrock-agentcore-sdk-python)
- [AgentCore Starter Toolkit](https://github.com/aws/bedrock-agentcore-starter-toolkit)
- [AgentCore Samples](https://github.com/awslabs/amazon-bedrock-agentcore-samples)

### Blogs
- [Building cost-effective RAG with S3 Vectors](https://aws.amazon.com/blogs/machine-learning/building-cost-effective-rag-applications-with-amazon-bedrock-knowledge-bases-and-amazon-s3-vectors/)
- [Multi-Agent Collaboration with Strands](https://aws.amazon.com/blogs/machine-learning/multi-agent-collaboration-patterns-with-strands-agents-and-amazon-nova/)

## 📝 License

This project is for educational purposes. See individual component licenses:
- Strands Agents: Apache 2.0
- AWS Services: AWS Customer Agreement

## 🎓 Learning Objectives

By completing this repository, you will:

✅ Understand Bedrock core capabilities  
✅ Build agents with action groups and knowledge bases  
✅ Implement multi-agent collaboration patterns (Agents as Tools, Swarm, Graph, Workflow)  
✅ Deploy production-ready agents to AgentCore  
✅ Deploy Strands agents to AWS Lambda with Function URLs  
✅ Optimize costs with S3 Vectors  
✅ Implement content safety with guardrails  
✅ Create async serverless pipelines  
✅ Monitor and observe agent behavior  
✅ Build interactive UIs for AI applications  
✅ Deploy full-stack applications with Terraform and CDK  
✅ Integrate Aurora Serverless with pgvector for RAG  
✅ Evaluate RAG quality with RAGAS metrics  
✅ Apply advanced RAG patterns (hybrid search, re-ranking, multi-collection, CRAG/Self-RAG, Text-to-SQL)  
✅ Build and benchmark governed enterprise Context Graphs with **AWS Context** and MCP  
✅ Deliver full-stack capstone apps (`1d Multi-Agent Orchestrator/`, `3c Application/`, `4-f1-pit-wall/`)

---

**Ready to build?** 

🎨 **Quick Demo:** `cd Sample_UI_for && streamlit run app.py`  
📚 **Learn:** Start with `1a Basic Bedrock/1-bedrock_intro.ipynb`  
🚀 **Deploy:** Follow guides in `3a Bedrock_Agents/`  
⚡ **Lambda:** Deploy a Strands agent in minutes with `cd "3d Lambda" && ./deploy.sh`  
🏗️ **Full Stack:** Build the complete app with `cd "3c Application" && terraform apply`
