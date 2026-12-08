"""Amazon Bedrock AgentCore Runtime entrypoint for a Strands + AWS Context MCP agent.

Run locally for testing:
  python 3_agentcore_runtime_agent.py

Invoke locally:
  curl -X POST http://localhost:8080/invocations \
    -H "Content-Type: application/json" \
    -d '{"prompt": "How is net revenue defined in our business context?"}'

Deploy to Bedrock AgentCore Runtime:
  agentcore configure -e 3_agentcore_runtime_agent.py
  agentcore launch
"""

from __future__ import annotations

import os

import httpx
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from dotenv import load_dotenv
from mcp.client.streamable_http import streamablehttp_client
from strands import Agent
from strands.models import BedrockModel
from strands.tools.mcp import MCPClient

from sigv4_auth import SigV4AuthHandler, get_context_mcp_endpoint

load_dotenv()

AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
AGENT_CONTEXT_ID = os.getenv("AGENT_CONTEXT_ID", "")
BEDROCK_MODEL_ID = os.getenv("BEDROCK_MODEL_ID", "us.anthropic.claude-sonnet-4-20250514-v1:0")

app = BedrockAgentCoreApp()


def _create_mcp_client(region: str) -> MCPClient:
    endpoint = get_context_mcp_endpoint(region)
    auth_handler = SigV4AuthHandler(region=region, service="context-mcp")

    def transport_factory():
        http_client = httpx.AsyncClient(
            auth=auth_handler,
            timeout=httpx.Timeout(connect=15.0, read=180.0, write=30.0, pool=15.0),
        )
        return streamablehttp_client(url=endpoint, http_client=http_client)

    return MCPClient(transport_factory)


@app.entrypoint
def invoke(payload: dict) -> dict:
    """AgentCore Runtime handler invoked on POST /invocations."""
    user_prompt = payload.get("prompt", "")
    if not user_prompt:
        return {"error": "Missing required 'prompt' field in request payload."}

    context_id = payload.get("agentContextId") or AGENT_CONTEXT_ID
    if not context_id:
        return {
            "error": (
                "No Agent Context ID configured. Set AGENT_CONTEXT_ID in the runtime "
                "environment or pass 'agentContextId' in the payload."
            )
        }

    model = BedrockModel(model_id=BEDROCK_MODEL_ID, region_name=AWS_REGION)
    system_prompt = (
        "You are an enterprise AI analyst powered by Amazon Bedrock AgentCore and AWS Context.\n"
        f"Use agentContextId='{context_id}' when calling AWS Context MCP tools.\n"
        "Always cite the specific tables, definitions, or documents returned by the context graph."
    )

    mcp_client = _create_mcp_client(AWS_REGION)
    with mcp_client:
        tools = mcp_client.list_tools_sync()
        agent = Agent(model=model, system_prompt=system_prompt, tools=tools)
        response = agent(user_prompt)

    return {
        "response": str(response),
        "agentContextId": context_id,
        "region": AWS_REGION,
    }


if __name__ == "__main__":
    app.run()
