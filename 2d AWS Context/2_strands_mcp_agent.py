"""Strands Agent wired to AWS Context via:
  1. --mode mcp   (default): AWS-managed remote MCP server over Streamable HTTP + SigV4
  2. --mode boto3          : Native Strands @tool wrappers around boto3.client('context')

Usage:
  # Using AWS-managed MCP Server (recommended)
  python 2_strands_mcp_agent.py --prompt "How do we calculate net revenue by region?"

  # Using direct boto3 @tool wrappers
  python 2_strands_mcp_agent.py --mode boto3 --prompt "Find tables related to customer churn"

  # Interactive REPL
  python 2_strands_mcp_agent.py
"""

from __future__ import annotations

import argparse
import json
import os
import sys

import boto3
import httpx
from botocore.config import Config
from dotenv import load_dotenv
from mcp.client.streamable_http import streamablehttp_client
from strands import Agent, tool
from strands.models import BedrockModel
from strands.tools.mcp import MCPClient

from sigv4_auth import SigV4AuthHandler, get_context_mcp_endpoint

load_dotenv()


def build_system_prompt(agent_context_id: str) -> str:
    return (
        "You are an enterprise data & business analyst assistant grounded in AWS Context.\n"
        f"Always pass agentContextId='{agent_context_id}' when calling AWS Context tools.\n"
        "Guidelines:\n"
        "- Use SearchAgentContext + TraverseAgentContext to inspect schemas, lineage, and business terms.\n"
        "- Use AgenticRetrieve for complex multi-hop business questions.\n"
        "- Cite the exact tables, metrics, policies, or documents returned by AWS Context.\n"
        "- Never fabricate business definitions or SQL columns that were not verified in the context graph."
    )


def create_mcp_client(region: str) -> MCPClient:
    """Create a Strands MCPClient connected to the AWS-managed AWS Context MCP server."""
    endpoint = get_context_mcp_endpoint(region)
    auth_handler = SigV4AuthHandler(region=region, service="context-mcp")

    def transport_factory():
        http_client = httpx.AsyncClient(
            auth=auth_handler,
            timeout=httpx.Timeout(connect=15.0, read=180.0, write=30.0, pool=15.0),
        )
        return streamablehttp_client(url=endpoint, http_client=http_client)

    return MCPClient(transport_factory)


def build_boto3_tools(region: str, default_context_id: str) -> list:
    """Alternative pattern: expose boto3.client('context') operations as Strands @tool functions."""
    context_client = boto3.client(
        "context",
        region_name=region,
        config=Config(read_timeout=180, connect_timeout=15),
    )

    @tool
    def search_agent_context(query: str, search_type: str = "AUTO", max_results: int = 10) -> str:
        """Search the AWS Context graph for business terms, tables, metrics, or documents."""
        resp = context_client.search_agent_context(
            agentContextId=default_context_id,
            query=query,
            searchType=search_type,
            maxResults=max_results,
        )
        return json.dumps(resp.get("items", []), indent=2, default=str)

    @tool
    def traverse_agent_context(node_id: str, direction: str = "BOTH", max_depth: int = 1) -> str:
        """Traverse neighboring nodes and relationships from a seed node_id in AWS Context."""
        resp = context_client.traverse_agent_context(
            agentContextId=default_context_id,
            nodeId=node_id,
            traversalStrategy={"direction": direction, "maxDepth": max_depth},
            maxResults=10,
        )
        return json.dumps(resp, indent=2, default=str)

    @tool
    def agentic_retrieve(question: str, max_iterations: int = 5) -> str:
        """Run managed multi-hop agentic retrieval over AWS Context for a natural-language question."""
        resp = context_client.agentic_retrieve(
            agentContextId=default_context_id,
            messages=[{"role": "USER", "content": question}],
            retrievalConfiguration={"maxIterations": max_iterations},
        )
        return json.dumps(resp, indent=2, default=str)

    return [search_agent_context, traverse_agent_context, agentic_retrieve]


def run_interactive_or_once(agent: Agent, prompt: str | None) -> None:
    if prompt:
        print(f"\nUser: {prompt}\n")
        result = agent(prompt)
        print(f"\nAgent:\n{result}")
        return

    print("Interactive AWS Context Agent (type 'exit' or 'quit' to stop)\n")
    while True:
        try:
            user_input = input("You> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break
        if not user_input or user_input.lower() in {"exit", "quit"}:
            break
        response = agent(user_input)
        print(f"\nAgent>\n{response}\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Strands Agent connected to AWS Context")
    parser.add_argument(
        "--mode",
        choices=["mcp", "boto3"],
        default="mcp",
        help="Connect via AWS-managed MCP server ('mcp') or direct boto3 @tools ('boto3')",
    )
    parser.add_argument(
        "--region",
        default=os.getenv("AWS_REGION", "us-east-1"),
        help="AWS region (GA: us-east-1, us-west-2, eu-west-1)",
    )
    parser.add_argument(
        "--context-id",
        default=os.getenv("AGENT_CONTEXT_ID", ""),
        help="AWS Context Agent Context ID or ARN",
    )
    parser.add_argument(
        "--model-id",
        default=os.getenv("BEDROCK_MODEL_ID", "us.anthropic.claude-sonnet-4-20250514-v1:0"),
        help="Bedrock model ID for Strands",
    )
    parser.add_argument(
        "--prompt",
        default=None,
        help="Optional single prompt (omit for interactive REPL)",
    )
    args = parser.parse_args()

    if not args.context_id or args.context_id.startswith("ac-xxxx"):
        print(
            "Error: Set AGENT_CONTEXT_ID in .env or pass --context-id <ac-...>",
            file=sys.stderr,
        )
        return 1

    model = BedrockModel(model_id=args.model_id, region_name=args.region)
    system_prompt = build_system_prompt(args.context_id)

    if args.mode == "mcp":
        print(f"Connecting to AWS Context MCP server: {get_context_mcp_endpoint(args.region)}")
        mcp_client = create_mcp_client(args.region)
        with mcp_client:
            tools = mcp_client.list_tools_sync()
            print(f"Discovered {len(tools)} AWS Context MCP tool(s).")
            agent = Agent(model=model, system_prompt=system_prompt, tools=tools)
            run_interactive_or_once(agent, args.prompt)
    else:
        print("Using direct boto3.client('context') Strands @tool wrappers.")
        tools = build_boto3_tools(args.region, args.context_id)
        agent = Agent(model=model, system_prompt=system_prompt, tools=tools)
        run_interactive_or_once(agent, args.prompt)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
