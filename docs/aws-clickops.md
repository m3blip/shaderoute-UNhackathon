# AWS ClickOps runbook

This runbook supports the narration/selection and hosting seams in
[the project plan](../AGENTS.md#where-it-goes-next). The
[two-call roadmap](two-call-routing-plan.md) keeps Bedrock Agent + KB on
OpenSearch Serverless, FastAPI on Lambda and the SSR frontend hosting plan.
Agent 1 proposes candidates; the backend computes metrics; Agent 2 selects and
narrates. These are application roles, not a requirement to create two separate
Bedrock Agent resources. Resource names below are deployment targets, not proof
that they have been created. Verify prerequisites before each console step.

Console steps that are one-time and faster to click than to script. Everything repeatable
(Lambdas, Function URL, IAM for the functions) lives in `infra/template.yaml` and deploys with
`sam deploy`. The console layout shifts between months: **the settings listed here are what
matter; button names are approximate.** Claude walks through each section live when we reach it.

Account: team account **481665111007** · IAM user **`Pratham`** (AdministratorAccess) · local CLI profile **`pratham`**
(`AWS_PROFILE=pratham`, pinned in `.claude/settings.local.json`) · Region: **us-east-1** for everything.
Pratham's Mac also has `default` and `koolshack` profiles that point at *other* accounts. Every command below
assumes `--profile pratham` or `AWS_PROFILE=pratham`.

---

## §0 Prerequisites (local machine)

Checked 2026-09-19: `aws` 2.34 ✅ · `sam` ❌ · `docker` ❌ · system `python3` is 3.9 (need 3.12).

```bash
brew install aws-sam-cli python@3.12
brew install colima docker && colima start        # Docker daemon, needed only by `sam build --use-container`
python3.12 -m venv .venv && source .venv/bin/activate
```

IAM permissions: nothing to do. `Pratham` has `AdministratorAccess` via group `admin` (verified 2026-09-19).
Bedrock model access: also already granted in this account (verified 2026-09-19, see §2).

---

## §1 S3 bucket for layers + KB docs

Console → S3 → **Create bucket**
- Name: `shaderoute-data-fivedegrees` (record it in `config.py` as `BUCKET`)
- Region: us-east-1
- Object Ownership: ACLs disabled (default)
- **Block Public Access: uncheck "Block all public access"** and acknowledge. Only `layers/*` will be public via policy; `kb/` stays private.
- Everything else default → Create.

Bucket → **Permissions** tab:

1. **Bucket policy** → Edit → paste (replace bucket name):
```json
{ "Version": "2012-10-17",
  "Statement": [ { "Sid": "PublicReadLayers", "Effect": "Allow", "Principal": "*",
                   "Action": "s3:GetObject",
                   "Resource": "arn:aws:s3:::shaderoute-data-fivedegrees/layers/*" } ] }
```
2. **CORS** → Edit → paste:
```json
[ { "AllowedHeaders": ["*"], "AllowedMethods": ["GET", "HEAD"],
    "AllowedOrigins": ["*"], "ExposeHeaders": [], "MaxAgeSeconds": 3000 } ]
```

Verify from terminal after the first upload:
```bash
curl -sI https://shaderoute-data-fivedegrees.s3.amazonaws.com/layers/sunlit/2026-09-21_15.geojson | head -3
curl -sI -H "Origin: http://localhost:5173" https://shaderoute-data-fivedegrees.s3.amazonaws.com/layers/pois.geojson | grep -i access-control
```
Both should return `200` and an `access-control-allow-origin: *` header.

---

## §2 Bedrock model access

**Already done in 481665111007** (verified 2026-09-19 with `get-foundation-model-availability`: all `AUTHORIZED`).
For reference, the console page is Amazon Bedrock → **Model access**. Model ids we use:
- Agent model: `us.anthropic.claude-sonnet-5` (cross-region inference profile; `anthropic.claude-sonnet-4-5-20250929-v1:0` also authorized)
- KB embeddings: `amazon.titan-embed-text-v2:0`

Original checklist:
- **Anthropic Claude Sonnet** (latest available in us-east-1): the agent's model
- **Amazon Titan Text Embeddings V2**: the KB embedding model

Verify:
```bash
aws bedrock list-foundation-models --profile pratham --region us-east-1 \
  --query "modelSummaries[?contains(modelId,'titan-embed-text-v2') || contains(modelId,'claude')].modelId"
```

---

## §3 Bedrock Knowledge Base (after the Bedrock / KB data upload)

Prepare entity and guidance documents under `backend/app/data/sources/kb/`,
then upload them to the bucket's `kb/` prefix. See the KB docs and Bedrock KB status entries
in [AGENTS.md](../AGENTS.md#plan--status); the routing pivot retains this work.

Console → Bedrock → Builder tools → **Knowledge Bases** → Create → **Knowledge Base with vector store**

**Step 1: details**
- Name: `shaderoute-kb`
- IAM: *Create and use a new service role*
- Data source type: **Amazon S3**

**Step 2: first data source (POIs, stations, neighborhoods)**
- Name: `kb-entities`
- S3 URI: `s3://shaderoute-data-fivedegrees/kb/`: then **exclusion pattern**: `guidance/*` (or list three inclusion prefixes if the UI allows). If the UI insists on one prefix, point it at `kb/poi/` now and add `kb/stations/`, `kb/neighborhoods/` as extra data sources afterwards.
- Parsing: default parser
- **Chunking strategy: No chunking** (one document = one chunk; our docs are pre-chunked)

**Step 3: embeddings + vector store**
- Embeddings model: **Titan Text Embeddings V2**, dimensions **1024**
- Vector store: **Quick create a new vector store → Amazon OpenSearch Serverless**
- Create. Quick-create takes ~5 min (collection, index, access policies, role).

**Add the second data source** (KB page → Data sources → Add)
- Name: `kb-guidance`, S3 URI `s3://shaderoute-data-fivedegrees/kb/guidance/`
- Chunking: **Fixed-size**, 300 tokens, 20 % overlap

**Sync** each data source (button on the KB page). Re-sync every time `kb/` changes.

**Cost control**: Console → OpenSearch Service → Serverless → Collections → the `bedrock-knowledge-base-*` collection:
- Check *Standby replicas*. Enabled doubles OCUs. If it can't be changed after creation, accept it for the hackathon.
- Serverless → Dashboard → **Capacity management** → set max indexing OCU and max search OCU to the minimum offered.

Verify a filtered retrieve (replace KB id):
```bash
aws bedrock-agent-runtime retrieve --region us-east-1 --knowledge-base-id XXXXXXXXXX \
  --retrieval-query '{"text":"somewhere to cool off"}' \
  --retrieval-configuration '{"vectorSearchConfiguration":{"numberOfResults":5,
     "filter":{"equals":{"key":"type","value":"cooling_center"}}}}' \
  --query "retrievalResults[].{score:score,loc:location.s3Location.uri}"
```

---

## §4 Bedrock Agent (after `sam deploy` has created `shaderoute-agent-tool`)

Console → Bedrock → **Agents** → Create Agent
- Name: `shaderoute-agent` → Create → opens the Agent builder.

**Agent builder**
- Service role: *Create and use a new service role*
- Model: latest **Claude Sonnet** available
- **Instructions**: paste from `data/kb/guidance/agent_instructions.md` (persona, always label estimates, no medical claims, always state the tradeoff line).
- User input: enabled.

**Action group** → Add
- Name: `routing`
- Type: **Define with API schemas**
- Invocation: **Select an existing Lambda function** → `shaderoute-agent-tool`, version `$LATEST`
- Schema: **Define via in-line schema editor** → paste `openapi.yaml` (every operation needs `operationId` + `description`; Bedrock rejects schemas without them).

**Knowledge base** → Add → `shaderoute-kb`
- Instructions for the agent: "Use to find refuge points (cooling centers, fountains, parks, shops), subway station characteristics, and neighborhood heat/air-quality context near the route's grid cells."

**Save → Prepare → Test** (right-hand chat). Try:
> Coolest way from Bryant Park to Penn Station at 3 pm, I'm heat-sensitive.

Open the **trace**. If the action-group call shows *AccessDenied*, the Lambda is missing its
resource policy: run:
```bash
aws lambda add-permission --region us-east-1 --function-name shaderoute-agent-tool \
  --statement-id bedrock-agent --action lambda:InvokeFunction \
  --principal bedrock.amazonaws.com --source-arn arn:aws:bedrock:us-east-1:<ACCOUNT>:agent/<AGENT_ID>
```

**Alias** → Create alias `live` → note **Agent ID** and **Alias ID**; set them as SAM parameters
(`AgentId`, `AgentAliasId`) and redeploy so `/chat` can call `invoke_agent`. (`TSTALIASID` works for the draft too.)

---

## §5 Planned hosting and IAM (verify against SAM before deployment)

Backend owner: Pratham. Keep FastAPI with the existing `mangum` handler behind a
Lambda Function URL. Configure `CORS_ORIGINS` for the deployed frontend, and keep
the Function URL CORS settings compatible. S3 stores data, not the SSR frontend.

Frontend hosting owners: Maitri + Pratham. Choose Cloudflare Workers via Lovable
or nitro `aws-lambda`; set `VITE_API_BASE_URL` to the backend Function URL.
Confirm that route geometry scored by the backend is also the geometry displayed
by the frontend once P5 is implemented.

The policy examples below describe the planned resources. Check the actual SAM
template, resource existence and account before applying them.

- `shaderoute-api` role: `s3:GetObject` on the bucket, `bedrock:InvokeAgent` on `arn:aws:bedrock:us-east-1:<ACCOUNT>:agent-alias/<AGENT_ID>/<ALIAS_ID>`.
- `shaderoute-agent-tool` role: `s3:GetObject` on the bucket; plus the resource policy above allowing `bedrock.amazonaws.com`.
- Function URL: `AuthType: NONE`, CORS `AllowOrigins: ["*"]`, `AllowMethods: ["*"]`, `AllowHeaders: ["*"]`.

---

## §6 Teardown (end of hackathon)

1. Bedrock → Agents → delete `shaderoute-agent` (and alias).
2. Bedrock → Knowledge Bases → delete `shaderoute-kb`.
3. **OpenSearch Serverless → Collections → delete `bedrock-knowledge-base-*`** ← the only thing that bills while idle.
4. `sam delete --stack-name shaderoute`.
5. S3 bucket: keep or empty + delete.
