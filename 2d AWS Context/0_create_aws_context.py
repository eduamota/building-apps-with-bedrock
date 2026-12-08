"""Create and manage an AWS Context end-to-end:
  S3 bucket -> upload sample CSVs & docs -> Glue Data Catalog tables -> Connection -> Agent Context.

Subcommands:
  1. bootstrap         - One-command full setup: creates S3 bucket, uploads sample data
                         from eval_dataset.json (CSVs + policy docs), registers Glue DB/tables,
                         creates the Glue Data Catalog connection, and creates the Agent Context.
  2. list              - List existing connections, ontologies, and agent contexts.
  3. create-connection - Connect an existing Glue Data Catalog or Bedrock Knowledge Base.
  4. create-context    - Create an Agent Context from an existing connection (or pass --bucket
                         to create the S3 bucket, upload data, and register Glue tables first).
  5. delete-context    - Delete an Agent Context.

Examples:
  # Full one-command bootstrap (creates S3 bucket, uploads data, registers Glue tables, creates Context)
  python 0_create_aws_context.py bootstrap \
    --region us-east-1 \
    --bucket my-aws-context-demo-123456 \
    --name enterprise-demo-context

  # Inspect existing AWS Context resources
  python 0_create_aws_context.py list --region us-east-1
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys
import time
import uuid
from pathlib import Path

import boto3
from botocore.exceptions import ClientError

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

DATASET_PATH = Path(__file__).parent / "eval_dataset.json"


def get_context_client(region: str):
    return boto3.client("context", region_name=region)


def get_account_id() -> str:
    return boto3.client("sts").get_caller_identity()["Account"]


def ensure_s3_bucket(region: str, bucket_name: str) -> str:
    """Create the S3 bucket if it does not already exist."""
    s3 = boto3.client("s3", region_name=region)
    try:
        s3.head_bucket(Bucket=bucket_name)
        print(f"S3 bucket already exists: s3://{bucket_name}")
        return bucket_name
    except ClientError as exc:
        code = str(exc.response.get("Error", {}).get("Code", ""))
        if code not in {"404", "NoSuchBucket", "NotFound"}:
            raise

    print(f"Creating S3 bucket: s3://{bucket_name} in {region}...")
    create_kwargs: dict = {"Bucket": bucket_name}
    if region != "us-east-1":
        create_kwargs["CreateBucketConfiguration"] = {"LocationConstraint": region}
    s3.create_bucket(**create_kwargs)
    print(f"Created S3 bucket: s3://{bucket_name}")
    return bucket_name


def rows_to_csv_bytes(rows: list[dict]) -> bytes:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def upload_sample_dataset_to_s3(region: str, bucket_name: str, dataset_path: Path = DATASET_PATH) -> dict:
    """Upload customers.csv, orders.csv, and policy/metric markdown docs to S3."""
    data = json.loads(dataset_path.read_text(encoding="utf-8"))
    s3 = boto3.client("s3", region_name=region)

    # 1. Upload structured tables as CSVs under dedicated Glue prefixes
    customers_key = "data/customers/customers.csv"
    orders_key = "data/orders/orders.csv"

    s3.put_object(
        Bucket=bucket_name,
        Key=customers_key,
        Body=rows_to_csv_bytes(data["customers"]),
        ContentType="text/csv",
    )
    s3.put_object(
        Bucket=bucket_name,
        Key=orders_key,
        Body=rows_to_csv_bytes(data["orders"]),
        ContentType="text/csv",
    )

    # 2. Upload unstructured policy & business-definition docs as Markdown
    uploaded_docs = []
    for doc in data["documents"]:
        safe_name = doc["doc_id"].replace(":", "_")
        doc_key = f"docs/{safe_name}.md"
        body = (
            f"# {doc['title']}\n\n"
            f"- **ID:** `{doc['doc_id']}`\n"
            f"- **Type:** `{doc['doc_type']}`\n"
            f"- **Status:** `{doc['status']}`\n\n"
            f"{doc['content']}\n"
        )
        s3.put_object(
            Bucket=bucket_name,
            Key=doc_key,
            Body=body.encode("utf-8"),
            ContentType="text/markdown",
        )
        uploaded_docs.append(f"s3://{bucket_name}/{doc_key}")

    print(
        f"Uploaded sample data to s3://{bucket_name}: "
        f"customers.csv ({len(data['customers'])} rows), "
        f"orders.csv ({len(data['orders'])} rows), "
        f"and {len(uploaded_docs)} markdown docs."
    )
    return {
        "customers_prefix": f"s3://{bucket_name}/data/customers/",
        "orders_prefix": f"s3://{bucket_name}/data/orders/",
        "docs_prefix": f"s3://{bucket_name}/docs/",
    }


def register_glue_tables(region: str, database_name: str, prefixes: dict) -> str:
    """Create Glue database and register customers + orders CSV tables over S3."""
    glue = boto3.client("glue", region_name=region)

    try:
        glue.create_database(
            DatabaseInput={
                "Name": database_name,
                "Description": "Sample enterprise revenue & customer tables for AWS Context showcase",
            }
        )
        print(f"Created Glue database: {database_name}")
    except ClientError as exc:
        if exc.response.get("Error", {}).get("Code") != "AlreadyExistsException":
            raise
        print(f"Glue database already exists: {database_name}")

    table_defs = [
        {
            "Name": "customers",
            "Description": "Enterprise and growth customer accounts",
            "Location": prefixes["customers_prefix"],
            "Columns": [
                {"Name": "customer_id", "Type": "string"},
                {"Name": "company_name", "Type": "string"},
                {"Name": "segment", "Type": "string"},
                {"Name": "region", "Type": "string"},
                {"Name": "status", "Type": "string"},
                {"Name": "mrr_usd", "Type": "double"},
            ],
        },
        {
            "Name": "orders",
            "Description": "Quarterly customer orders with gross, discount, and refund amounts",
            "Location": prefixes["orders_prefix"],
            "Columns": [
                {"Name": "order_id", "Type": "string"},
                {"Name": "customer_id", "Type": "string"},
                {"Name": "quarter", "Type": "string"},
                {"Name": "gross_amount_usd", "Type": "double"},
                {"Name": "discount_usd", "Type": "double"},
                {"Name": "refund_usd", "Type": "double"},
                {"Name": "status", "Type": "string"},
            ],
        },
    ]

    for tbl in table_defs:
        table_input = {
            "Name": tbl["Name"],
            "Description": tbl["Description"],
            "TableType": "EXTERNAL_TABLE",
            "Parameters": {
                "classification": "csv",
                "skip.header.line.count": "1",
            },
            "StorageDescriptor": {
                "Columns": tbl["Columns"],
                "Location": tbl["Location"],
                "InputFormat": "org.apache.hadoop.mapred.TextInputFormat",
                "OutputFormat": "org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat",
                "SerdeInfo": {
                    "SerializationLibrary": "org.apache.hadoop.hive.serde2.OpenCSVSerde",
                    "Parameters": {"separatorChar": ","},
                },
            },
        }
        try:
            glue.create_table(DatabaseName=database_name, TableInput=table_input)
            print(f"Registered Glue table: {database_name}.{tbl['Name']} -> {tbl['Location']}")
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") != "AlreadyExistsException":
                raise
            glue.update_table(DatabaseName=database_name, TableInput=table_input)
            print(f"Updated Glue table: {database_name}.{tbl['Name']} -> {tbl['Location']}")

    account_id = get_account_id()
    return f"arn:aws:glue:{region}:{account_id}:catalog"


def build_data_dictionary_markdown(dataset_path: Path = DATASET_PATH, glue_db: str = "aws_context_demo_db") -> bytes:
    """Build a curated Markdown data dictionary from eval_dataset.json for StartTask ingestion.

    Intentionally excludes deprecated documents so only authoritative business rules,
    policies, and table schemas are ingested into AWS Context.
    """
    data = json.loads(dataset_path.read_text(encoding="utf-8"))
    lines = [
        "# Enterprise Revenue & Customer Data Dictionary (2026 Authoritative)",
        "",
        "## Authoritative Business Definitions & Policies",
        "",
    ]
    for doc in data["documents"]:
        if doc.get("status") == "deprecated":
            continue
        lines.extend(
            [
                f"### {doc['title']} (`{doc['doc_id']}`)",
                f"- **Type:** {doc['doc_type']}",
                f"- **Status:** {doc['status']}",
                f"- **Definition:** {doc['content']}",
                "",
            ]
        )

    lines.extend(
        [
            f"## Structured Data Warehouse Tables (Glue Database: `{glue_db}`)",
            "",
            f"### Table `{glue_db}.customers`",
            "- **Primary Key:** `customer_id`",
            "- **Columns:** `customer_id` (string), `company_name` (string), `segment` (string: enterprise | growth), "
            "`region` (string: us-east | us-west | eu-west), `status` (string: active | trial | churned), `mrr_usd` (double)",
            "- **Business Rule:** An **Active Enterprise Customer** satisfies `segment = 'enterprise' AND status = 'active'`.",
            "",
            f"### Table `{glue_db}.orders`",
            "- **Primary Key:** `order_id`",
            f"- **Foreign Key:** `customer_id` joins to `{glue_db}.customers.customer_id`",
            "- **Columns:** `order_id` (string), `customer_id` (string), `quarter` (string, e.g. '2026-Q3'), "
            "`gross_amount_usd` (double), `discount_usd` (double), `refund_usd` (double), `status` (string: completed | cancelled)",
            "- **Business Rule:** **Net Revenue** = `SUM(gross_amount_usd - discount_usd - refund_usd)` WHERE `status = 'completed'`.",
            "",
            "## Verified Analytical SQL Examples",
            "",
            "```sql",
            "-- 2026-Q3 Net Revenue for Active Enterprise Customers in us-east",
            f"SELECT SUM(o.gross_amount_usd - o.discount_usd - o.refund_usd) AS net_revenue_usd",
            f"FROM {glue_db}.orders o",
            f"JOIN {glue_db}.customers c ON o.customer_id = c.customer_id",
            "WHERE o.quarter = '2026-Q3' AND o.status = 'completed'",
            "  AND c.segment = 'enterprise' AND c.status = 'active' AND c.region = 'us-east';",
            "```",
            "",
        ]
    )
    return "\n".join(lines).encode("utf-8")


def ingest_data_dictionary(
    client,
    agent_context_id: str,
    glue_db: str = "aws_context_demo_db",
    wait: bool = True,
    timeout_s: int = 300,
    poll_s: int = 10,
) -> dict:
    """Ingest curated business definitions & table schemas into AWS Context via StartTask."""
    md_bytes = build_data_dictionary_markdown(glue_db=glue_db)
    resp = client.start_task(
        agentContextId=agent_context_id,
        clientToken=str(uuid.uuid4()),
        description="Ingest curated enterprise revenue & policy data dictionary",
        inputConfiguration={
            "importDataDictionary": {
                "documents": [
                    {
                        "name": "enterprise_revenue_data_dictionary.md",
                        "contentType": "MARKDOWN",
                        "content": md_bytes,
                    }
                ]
            }
        },
    )
    task_id = resp.get("taskId") or resp.get("id")
    print(f"Started AWS Context ingestion task: {task_id}")
    print(json.dumps(resp, indent=2, default=str))

    if not wait or not task_id:
        return resp

    deadline = time.time() + timeout_s
    while time.time() < deadline:
        status_resp = client.get_task(agentContextId=agent_context_id, taskId=task_id)
        status = status_resp.get("status", "UNKNOWN")
        print(f"  [task={task_id} status={status}] waiting for ingestion...")
        if status in {"COMPLETED", "SUCCEEDED", "SUCCESS"}:
            print("Ingestion task completed:")
            print(json.dumps(status_resp, indent=2, default=str))
            return status_resp
        if status in {"FAILED", "CANCELLED", "CANCELED"}:
            raise RuntimeError(
                f"Ingestion task {task_id} ended with status {status}:\n{json.dumps(status_resp, indent=2, default=str)}"
            )
        time.sleep(poll_s)

    raise TimeoutError(f"Timed out after {timeout_s}s waiting for task {task_id}.")


def cmd_inspect(client, args: argparse.Namespace) -> None:
    print(f"=== get_agent_context({args.context_id}) ===")
    ac = client.get_agent_context(agentContextId=args.context_id)
    print(json.dumps(ac, indent=2, default=str))

    for mapping in ac.get("connectionMappings", []):
        cid = mapping.get("connectionId")
        if cid:
            print(f"\n=== get_connection({cid}) ===")
            try:
                conn = client.get_connection(connectionId=cid)
                print(json.dumps(conn, indent=2, default=str))
            except Exception as exc:
                print(f"  Could not fetch connection details: {exc}")

    print("\n=== Available AWS Context Operations (sync/ingest/task) ===")
    ops = [
        op for op in client.meta.service_model.operation_names
        if any(k in op.lower() for k in ("sync", "ingest", "task", "change", "connection"))
    ]
    print(" ", ", ".join(ops))


def cmd_list(client) -> None:
    print("=== Connections ===")
    conns = client.list_connections(maxResults=25).get("items", [])
    if not conns:
        print("  (none)")
    for c in conns:
        print(f"  - id={c.get('id')} | name={c.get('name')} | type={c.get('type')} | status={c.get('status')}")

    print("\n=== Ontologies ===")
    ontologies = client.list_ontologies(maxResults=25).get("items", [])
    if not ontologies:
        print("  (none)")
    for o in ontologies:
        print(f"  - id={o.get('id')} | name={o.get('name')}")

    print("\n=== Agent Contexts ===")
    contexts = client.list_agent_contexts(maxResults=25).get("items", [])
    if not contexts:
        print("  (none)")
    for ac in contexts:
        print(
            f"  - id={ac.get('id') or ac.get('agentContextId')} | "
            f"name={ac.get('name')} | status={ac.get('status')}"
        )


def ensure_context_iam_role(region: str, bucket_name: str, role_name: str = "AWSContextDemoConnectionRole") -> str:
    """Create (or reuse) an IAM role that AWS Context can assume for Glue + S3 ingestion & access."""
    iam = boto3.client("iam")
    account_id = get_account_id()

    trust_policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Principal": {"Service": "context.amazonaws.com"},
                "Action": ["sts:AssumeRole", "sts:SetContext"],
                "Condition": {
                    "StringEquals": {"aws:SourceAccount": account_id},
                    "ArnLike": {"aws:SourceArn": f"arn:aws:context:{region}:{account_id}:*"},
                },
            }
        ],
    }

    created_new = False
    try:
        role_arn = iam.get_role(RoleName=role_name)["Role"]["Arn"]
        print(f"Reusing existing IAM role: {role_arn}")
    except ClientError as exc:
        if exc.response.get("Error", {}).get("Code") != "NoSuchEntity":
            raise
        resp = iam.create_role(
            RoleName=role_name,
            AssumeRolePolicyDocument=json.dumps(trust_policy),
            Description="IAM role for AWS Context Glue Data Catalog & S3 demo connection",
        )
        role_arn = resp["Role"]["Arn"]
        created_new = True
        print(f"Created IAM role: {role_arn}")

    inline_policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Sid": "GlueCatalogRead",
                "Effect": "Allow",
                "Action": [
                    "glue:GetDatabase",
                    "glue:GetDatabases",
                    "glue:GetTable",
                    "glue:GetTables",
                    "glue:GetPartition",
                    "glue:GetPartitions",
                ],
                "Resource": "*",
            },
            {
                "Sid": "S3DemoBucketRead",
                "Effect": "Allow",
                "Action": ["s3:GetObject", "s3:ListBucket", "s3:GetBucketLocation"],
                "Resource": [f"arn:aws:s3:::{bucket_name}", f"arn:aws:s3:::{bucket_name}/*"],
            },
            {
                "Sid": "AWSContextIngestion",
                "Effect": "Allow",
                "Action": ["context:*"],
                "Resource": "*",
            },
        ],
    }
    iam.put_role_policy(
        RoleName=role_name,
        PolicyName="AWSContextDemoGlueS3Policy",
        PolicyDocument=json.dumps(inline_policy),
    )

    if created_new:
        print("Waiting 10s for IAM role propagation...")
        time.sleep(10)

    return role_arn


def create_connection(
    client,
    name: str,
    conn_type: str,
    source_arn: str,
    ingestion_role_arn: str,
    access_role_arn: str | None = None,
) -> dict:
    payload: dict = {
        "clientToken": str(uuid.uuid4()),
        "name": name,
        "dataSource": {
            "type": conn_type,
            "location": {"arn": source_arn},
        },
        "ingestionConfig": {"roleArn": ingestion_role_arn},
        "publish": True,
    }
    if access_role_arn or ingestion_role_arn:
        payload["accessConfig"] = {"iamRole": {"roleArn": access_role_arn or ingestion_role_arn}}
    return client.create_connection(**payload)


SAMPLE_ONTOLOGY_TURTLE = """@prefix : <http://example.com/enterprise-revenue#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

<http://example.com/enterprise-revenue> a owl:Ontology ;
    rdfs:label "Enterprise Revenue Ontology" ;
    rdfs:comment "Defines Active Enterprise Customers, Orders, Net Revenue metrics, and governing policies." .

:Customer a owl:Class ;
    rdfs:label "Customer" ;
    rdfs:comment "An enterprise or growth customer account from the customers table." .

:Order a owl:Class ;
    rdfs:label "Order" ;
    rdfs:comment "A quarterly customer order containing gross, discount, and refund amounts." .

:Metric a owl:Class ;
    rdfs:label "Business Metric" ;
    rdfs:comment "A curated financial KPI such as Net Revenue." .

:Policy a owl:Class ;
    rdfs:label "Enterprise Policy" ;
    rdfs:comment "Authoritative refund, SLA, data retention, or onboarding policy." .

:placedBy a owl:ObjectProperty ;
    rdfs:label "placed by" ;
    rdfs:domain :Order ;
    rdfs:range :Customer .

:computedFrom a owl:ObjectProperty ;
    rdfs:label "computed from" ;
    rdfs:domain :Metric ;
    rdfs:range :Order .

:governedBy a owl:ObjectProperty ;
    rdfs:label "governed by" ;
    rdfs:domain :Metric ;
    rdfs:range :Policy .
"""


def resolve_ontology_id(client, explicit_ontology_id: str | None) -> str:
    if explicit_ontology_id:
        return explicit_ontology_id

    ontologies = client.list_ontologies(maxResults=10).get("items", [])
    if ontologies:
        chosen = ontologies[0]["id"]
        print(f"Auto-selected existing ontologyId: {chosen} ({ontologies[0].get('name', 'unnamed')})")
        return chosen

    print("No existing ontologies found — creating EnterpriseRevenueOntology (OWL Turtle)...")
    resp = client.create_ontology(
        name="EnterpriseRevenueOntology",
        sourceFormat="TURTLE",
        source=SAMPLE_ONTOLOGY_TURTLE,
    )
    ontology_id = resp.get("id") or resp.get("ontologyId")
    print(f"Created ontology: {ontology_id}")
    return ontology_id


def wait_for_agent_context(client, agent_context_id: str, timeout_s: int = 300, poll_s: int = 10) -> dict:
    """Poll get_agent_context until ACTIVE or a terminal failure state."""
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        resp = client.get_agent_context(agentContextId=agent_context_id)
        status = resp.get("status", "UNKNOWN")
        print(f"  [status={status}] waiting for Agent Context {agent_context_id}...")
        if status in {"ACTIVE", "READY"}:
            return resp
        if status in {"FAILED", "CREATE_FAILED", "DELETED"}:
            raise RuntimeError(
                f"Agent Context entered terminal state: {status}\n{json.dumps(resp, indent=2, default=str)}"
            )
        time.sleep(poll_s)
    raise TimeoutError(
        f"Timed out after {timeout_s}s waiting for Agent Context {agent_context_id} to become ACTIVE."
    )


def create_agent_context_resource(
    client,
    region: str,
    name: str,
    description: str,
    connection_id: str,
    connection_type: str,
    ontology_id: str | None = None,
    kb_connection_id: str | None = None,
    curation_policy_id: str | None = None,
    wait: bool = True,
) -> dict:
    # AWS-managed ontologies omit the account ID in the ARN (e.g., arn:aws:context:<region>::ontology/data).
    # GLUE_DATA_CATALOG / SNOWFLAKE / DATABRICKS require the AWS-managed Data ontology;
    # custom ontologies are only supported on BEDROCK_KNOWLEDGE_BASE connections.
    if connection_type == "BEDROCK_KNOWLEDGE_BASE":
        resolved_ontology = resolve_ontology_id(client, ontology_id)
    else:
        resolved_ontology = ontology_id or f"arn:aws:context:{region}::ontology/data"

    primary_mapping: dict = {
        "connectionId": connection_id,
        "type": connection_type,
        "ontologyMappings": [{"ontologyId": resolved_ontology}],
    }

    connection_mappings = [primary_mapping]

    if kb_connection_id:
        resolved_ontology = resolve_ontology_id(client, ontology_id)
        connection_mappings.append(
            {
                "connectionId": kb_connection_id,
                "type": "BEDROCK_KNOWLEDGE_BASE",
                "ontologyMappings": [{"ontologyId": resolved_ontology}],
            }
        )

    create_kwargs: dict = {
        "clientToken": str(uuid.uuid4()),
        "name": name,
        "description": description,
        "connectionMappings": connection_mappings,
        "entityResolutionConfig": {"status": "ENABLED"},
        "tags": {"Project": "building-apps-with-bedrock", "Module": "2d-aws-context"},
    }
    if curation_policy_id:
        create_kwargs["curationPolicyIds"] = [curation_policy_id]

    resp = client.create_agent_context(**create_kwargs)
    agent_context_id = resp.get("agentContextId") or resp.get("id")
    print("Submitted CreateAgentContext request:")
    print(json.dumps(resp, indent=2, default=str))

    if wait and agent_context_id:
        final_resp = wait_for_agent_context(client, agent_context_id)
        print("\nAgent Context is ACTIVE:")
        print(json.dumps(final_resp, indent=2, default=str))
        print(f"\nAdd this to your .env:\n  AGENT_CONTEXT_ID={agent_context_id}")
        return final_resp
    return resp


def cmd_bootstrap(client, args: argparse.Namespace) -> None:
    """Full end-to-end setup: S3 bucket -> upload sample data -> Glue tables -> Connection -> Agent Context."""
    bucket_name = args.bucket or f"aws-context-demo-{get_account_id()}-{args.region}"

    # 1. Create S3 bucket & upload sample CSVs + markdown policy docs
    ensure_s3_bucket(args.region, bucket_name)
    prefixes = upload_sample_dataset_to_s3(args.region, bucket_name)

    # 2. Register Glue Data Catalog database & tables pointing at S3
    glue_catalog_arn = register_glue_tables(args.region, args.glue_db, prefixes)

    # 3. Ensure IAM role for AWS Context connection ingestion + access
    role_arn = args.role_arn or ensure_context_iam_role(args.region, bucket_name)

    # 4. Reuse existing connection with the same name or create a new one
    conn_name = f"{args.name}-glue-conn"
    existing_conns = client.list_connections(maxResults=50).get("items", [])
    matched_conn = next((c for c in existing_conns if c.get("name") == conn_name), None)
    if matched_conn:
        connection_id = matched_conn.get("id") or matched_conn.get("arn")
        print(f"Reusing existing AWS Context Connection: {connection_id} ({conn_name})")
    else:
        conn_resp = create_connection(
            client=client,
            name=conn_name,
            conn_type="GLUE_DATA_CATALOG",
            source_arn=glue_catalog_arn,
            ingestion_role_arn=role_arn,
            access_role_arn=role_arn,
        )
        connection_id = conn_resp.get("id") or conn_resp.get("arn")
        print(f"Created AWS Context Connection: {connection_id}")

    # 5. Create Agent Context & wait for ACTIVE
    create_agent_context_resource(
        client=client,
        region=args.region,
        name=args.name,
        description=args.description,
        connection_id=connection_id,
        connection_type="GLUE_DATA_CATALOG",
        ontology_id=args.ontology_id,
        kb_connection_id=args.kb_connection_id,
        curation_policy_id=args.curation_policy_id,
        wait=args.wait,
    )


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--region",
        default=os.getenv("AWS_REGION", "us-east-1"),
        help="AWS Context GA region (us-east-1, us-west-2, eu-west-1)",
    )

    parser = argparse.ArgumentParser(description="Create and manage AWS Context resources")
    sub = parser.add_subparsers(dest="command", required=True)

    # One-command full bootstrap
    p_boot = sub.add_parser(
        "bootstrap",
        parents=[common],
        help="Create S3 bucket, upload sample data, register Glue tables, and create Agent Context",
    )
    p_boot.add_argument("--bucket", default=None, help="S3 bucket name (auto-generated if omitted)")
    p_boot.add_argument("--glue-db", default="aws_context_demo_db", help="Glue database name")
    p_boot.add_argument("--name", default="enterprise-demo-context", help="Agent Context name")
    p_boot.add_argument(
        "--description",
        default="Enterprise context graph connecting S3/Glue tables and business definitions",
    )
    p_boot.add_argument("--role-arn", default=None, help="Optional IAM role ARN for connection data access")
    p_boot.add_argument("--kb-connection-id", default=None, help="Optional Bedrock KB connection ID")
    p_boot.add_argument("--ontology-id", default=None, help="Ontology ID (auto-selected if omitted)")
    p_boot.add_argument("--curation-policy-id", default=None, help="Optional curation policy ID")
    p_boot.add_argument("--no-wait", dest="wait", action="store_false", help="Do not poll until ACTIVE")

    sub.add_parser("list", parents=[common], help="List connections, ontologies, and agent contexts")

    p_insp = sub.add_parser("inspect", parents=[common], help="Inspect an Agent Context, its connections, and tasks")
    p_insp.add_argument("--context-id", required=True, help="Agent Context ID or ARN to inspect")

    p_ing = sub.add_parser(
        "ingest",
        parents=[common],
        help="Ingest curated business definitions & table schemas into an Agent Context via StartTask",
    )
    p_ing.add_argument("--context-id", required=True, help="Target Agent Context ID or ARN")
    p_ing.add_argument("--glue-db", default="aws_context_demo_db", help="Glue database name to document")
    p_ing.add_argument("--no-wait", dest="wait", action="store_false", help="Do not poll get_task until COMPLETED")

    p_conn = sub.add_parser("create-connection", parents=[common], help="Create an AWS Context data connection")
    p_conn.add_argument("--name", required=True, help="Connection name")
    p_conn.add_argument(
        "--type",
        required=True,
        choices=["GLUE_DATA_CATALOG", "BEDROCK_KNOWLEDGE_BASE", "DATABRICKS", "SNOWFLAKE"],
    )
    p_conn.add_argument("--source-arn", required=True, help="ARN of the Glue catalog or Bedrock KB")
    p_conn.add_argument("--role-arn", required=True, help="IAM role ARN for ingestionConfig and accessConfig")

    p_ctx = sub.add_parser(
        "create-context",
        parents=[common],
        help="Create an Agent Context from an existing connection",
    )
    p_ctx.add_argument("--name", default="enterprise-demo-context", help="Agent Context name")
    p_ctx.add_argument(
        "--description",
        default="Enterprise context graph connecting structured Glue tables and business definitions",
    )
    p_ctx.add_argument("--connection-id", required=True, help="Primary connection ID (conn-...) or ARN")
    p_ctx.add_argument(
        "--connection-type",
        default="GLUE_DATA_CATALOG",
        choices=["GLUE_DATA_CATALOG", "BEDROCK_KNOWLEDGE_BASE", "DATABRICKS", "SNOWFLAKE"],
    )
    p_ctx.add_argument("--kb-connection-id", default=None, help="Optional Bedrock KB connection ID")
    p_ctx.add_argument("--ontology-id", default=None, help="Ontology ID (auto-selected if omitted)")
    p_ctx.add_argument("--curation-policy-id", default=None, help="Optional curation policy ID")
    p_ctx.add_argument("--no-wait", dest="wait", action="store_false", help="Do not poll until ACTIVE")

    p_del = sub.add_parser("delete-context", parents=[common], help="Delete an Agent Context")
    p_del.add_argument("--context-id", required=True, help="Agent Context ID or ARN to delete")

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    client = get_context_client(args.region)

    try:
        if args.command == "bootstrap":
            cmd_bootstrap(client, args)
        elif args.command == "list":
            cmd_list(client)
        elif args.command == "inspect":
            cmd_inspect(client, args)
        elif args.command == "ingest":
            ingest_data_dictionary(
                client=client,
                agent_context_id=args.context_id,
                glue_db=args.glue_db,
                wait=args.wait,
            )
        elif args.command == "create-connection":
            resp = create_connection(client, args.name, args.type, args.source_arn, args.role_arn)
            print(json.dumps(resp, indent=2, default=str))
        elif args.command == "create-context":
            create_agent_context_resource(
                client=client,
                region=args.region,
                name=args.name,
                description=args.description,
                connection_id=args.connection_id,
                connection_type=args.connection_type,
                ontology_id=args.ontology_id,
                kb_connection_id=args.kb_connection_id,
                curation_policy_id=args.curation_policy_id,
                wait=args.wait,
            )
        elif args.command == "delete-context":
            resp = client.delete_agent_context(agentContextId=args.context_id)
            print(json.dumps(resp, indent=2, default=str))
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
