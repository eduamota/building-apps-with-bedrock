"""Direct boto3.client('context') demo for AWS Context primitives.

Demonstrates:
  1. list_agent_contexts    - Discover Agent Contexts in the region
  2. search_agent_context   - Low-level keyword/semantic/auto entity search
  3. traverse_agent_context - Walk graph edges from a seed node ID
  4. agentic_retrieve       - High-level managed multi-hop retrieval with citations

Usage:
  python 1_boto3_context_primitives.py --query "How is net revenue calculated?"
"""

from __future__ import annotations

import argparse
import json
import os
import sys

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError
from dotenv import load_dotenv

load_dotenv()


def build_context_client(region: str):
    """Create a boto3 client for AWS Context with extended read timeout.

    AWS recommends raising the default 60s read timeout to >=120s for
    multi-hop agentic_retrieve operations.
    """
    return boto3.client(
        "context",
        region_name=region,
        config=Config(read_timeout=180, connect_timeout=15, retries={"max_attempts": 2}),
    )


def resolve_agent_context_id(client, explicit_id: str | None) -> str:
    """Return explicit Agent Context ID or pick the first one in the account/region."""
    if explicit_id and not explicit_id.startswith("ac-xxxx"):
        return explicit_id

    print("No AGENT_CONTEXT_ID provided — calling list_agent_contexts()...")
    resp = client.list_agent_contexts()
    contexts = resp.get("agentContexts", resp.get("items", []))
    if not contexts:
        raise RuntimeError(
            "No Agent Contexts found in this region. "
            "Create one in the AWS Context console first or pass --context-id."
        )

    first = contexts[0]
    context_id = first.get("agentContextId") or first.get("id") or first.get("arn")
    print(f"Using discovered Agent Context: {context_id}")
    return context_id


def demo_search_and_traverse(client, agent_context_id: str, query: str) -> None:
    """Run low-level SearchAgentContext followed by TraverseAgentContext."""
    print(f"\n=== 1. search_agent_context(query={query!r}, searchType='AUTO') ===")
    search_resp = client.search_agent_context(
        agentContextId=agent_context_id,
        query=query,
        searchType="AUTO",  # KEYWORD | SEMANTIC | AUTO
        maxResults=5,
    )

    items = search_resp.get("items", [])
    print(f"Found {len(items)} matching graph nodes:")
    for idx, item in enumerate(items, start=1):
        print(
            f"  {idx}. nodeId={item.get('nodeId')} | "
            f"score={item.get('score')} | "
            f"summary={item.get('summary', 'N/A')}"
        )

    if not items:
        return

    top_node_id = items[0]["nodeId"]
    print(f"\n=== 2. traverse_agent_context(nodeId={top_node_id!r}) ===")
    traverse_resp = client.traverse_agent_context(
        agentContextId=agent_context_id,
        nodeId=top_node_id,
        traversalStrategy={"direction": "BOTH", "maxDepth": 1},
        maxResults=10,
    )
    print(json.dumps(traverse_resp, indent=2, default=str))


def demo_agentic_retrieve(client, agent_context_id: str, query: str) -> None:
    """Run high-level AgenticRetrieve for multi-hop grounded retrieval."""
    print(f"\n=== 3. agentic_retrieve(query={query!r}) ===")
    response = client.agentic_retrieve(
        agentContextId=agent_context_id,
        messages=[{"role": "USER", "content": query}],
        retrievalConfiguration={"maxIterations": 5},
    )

    retrieved = response.get("retrievedContext", [])
    if retrieved:
        print(f"Retrieved {len(retrieved)} context item(s):")
        for idx, item in enumerate(retrieved, start=1):
            print(f"\n--- Context Item {idx} ---")
            print(json.dumps(item, indent=2, default=str))
    else:
        print(json.dumps(response, indent=2, default=str))


def main() -> int:
    parser = argparse.ArgumentParser(description="AWS Context boto3 primitives demo")
    parser.add_argument(
        "--region",
        default=os.getenv("AWS_REGION", "us-east-1"),
        help="AWS region (GA: us-east-1, us-west-2, eu-west-1)",
    )
    parser.add_argument(
        "--context-id",
        default=os.getenv("AGENT_CONTEXT_ID"),
        help="AWS Context Agent Context ID or ARN",
    )
    parser.add_argument(
        "--query",
        default="What tables and business definitions relate to customer orders and revenue?",
        help="Natural-language query to run against AWS Context",
    )
    parser.add_argument(
        "--skip-agentic",
        action="store_true",
        help="Skip agentic_retrieve (only run search + traverse)",
    )
    args = parser.parse_args()

    try:
        client = build_context_client(args.region)
        agent_context_id = resolve_agent_context_id(client, args.context_id)

        demo_search_and_traverse(client, agent_context_id, args.query)
        if not args.skip_agentic:
            demo_agentic_retrieve(client, agent_context_id, args.query)
    except ClientError as exc:
        err = exc.response.get("Error", {})
        print(f"AWS ClientError ({err.get('Code')}): {err.get('Message')}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
