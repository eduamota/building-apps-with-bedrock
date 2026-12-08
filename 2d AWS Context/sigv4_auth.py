"""AWS SigV4 authentication handler for httpx (used with AWS Context MCP server).

The AWS-managed AWS Context MCP server uses:
  - Endpoint: https://context-mcp.<region>.api.aws/mcp
  - Transport: MCP Streamable HTTP
  - SigV4 signing service name: "context-mcp"
"""

from __future__ import annotations

import boto3
import httpx
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest


class SigV4AuthHandler(httpx.Auth):
    """httpx.Auth implementation that signs outbound HTTP requests with AWS SigV4."""

    requires_request_body = True

    def __init__(
        self,
        region: str = "us-east-1",
        service: str = "context-mcp",
        session: boto3.Session | None = None,
    ) -> None:
        self.region = region
        self.service = service
        self.session = session or boto3.Session(region_name=region)

    def auth_flow(self, request: httpx.Request):
        credentials = self.session.get_credentials()
        if credentials is None:
            raise RuntimeError(
                "No AWS credentials found for SigV4 signing. "
                "Configure AWS credentials via environment variables, ~/.aws/credentials, or an IAM role."
            )

        frozen_creds = credentials.get_frozen_credentials()

        # Copy headers excluding any stale Authorization/SigV4 headers before re-signing
        headers = {
            k: v
            for k, v in request.headers.items()
            if k.lower() not in {"authorization", "x-amz-date", "x-amz-security-token", "x-amz-content-sha256"}
        }

        aws_request = AWSRequest(
            method=request.method,
            url=str(request.url),
            data=request.content,
            headers=headers,
        )
        SigV4Auth(frozen_creds, self.service, self.region).add_auth(aws_request)

        for key, value in aws_request.headers.items():
            request.headers[key] = value

        yield request


def get_context_mcp_endpoint(region: str = "us-east-1") -> str:
    """Return the regional AWS-managed AWS Context MCP server URL."""
    return f"https://context-mcp.{region}.api.aws/mcp"
