# CreativeGraph AI

**Agentic Creative Intelligence OS — graph-grounded creative operations, asset lineage, rights review and campaign scenario intelligence.**

An independent, Adobe-oriented reference implementation. It is not an Adobe product, plugin certification, or an affiliated project. All bundled brands, license references and campaign data are fictional.

## Why it exists

A creative asset is more than a file: it can be derived from source photographs, governed by a brand, deployed across campaigns, and associated with audience segments. CreativeGraph builds a versioned relationship graph around that lifecycle. The system discovers the transitive blast radius of a change, reviews inherited rights and brand metadata, models explicitly supplied campaign assumptions, evaluates evidence consistency, and creates independently reviewed manual change requests.

## Product features

| Capability | Implementation |
|---|---|
| Asset genealogy | Directed acyclic lineage, multi-parent derivations, shortest evidence paths |
| GraphRAG | Lexical cosine ranking + graph reachability; node digests and relationship evidence |
| Temporal graph | Immutable versioned snapshots, SHA-256 integrity, optimistic concurrency |
| Image ingestion | Actual raster validation, SHA-256 content addressing, dimensions, dominant palette |
| Rights intelligence | Expiration, territory, channel, missing evidence, inherited derivative permissions |
| Brand change | Transitive affected assets/campaigns; logo, tags and palette metadata validation |
| Campaign forecasting | CTR/CVR scenario sensitivity, revenue, ad spend, ROAS; explicit assumptions |
| Agent orchestration | Eight native LangGraph specialist subgraphs, fan-out/join, bounded retry; tested local alternative |
| LLM creative advisor | Optional external OpenAI-compatible-model brief via OpenAI API, allowlisted evidence references; no tools |
| Governance | Fail-closed policies, independent reviewer, version/digest checks, durable manual outbox |
| API & UI | FastAPI, responsive dashboard, interactive graph preview, scenario lab, review and ingestion |
| Adobe Firefly | Explicit opt-in API client for image generation; mocked integration test |
| MCP | Read-only stdio tools for rights review and run retrieval, fixed operator-supplied tenant |
| Deployment | Non-root Docker, Compose, CI test workflow |

## Visual product walkthrough

Repository-owned, self-contained SVG diagrams and charts. Sample metrics use fictional data; these are documentation graphics, not screenshots of the running dashboard.

### Creative knowledge graph

![Creative knowledge graph](docs/creativegraph-visuals/01-creative-knowledge-graph.svg)

Conceptual graph schema connecting original assets, derivatives, campaigns, rights, brand and audiences.

### Multi-agent execution architecture

![Multi-agent execution architecture](docs/creativegraph-visuals/02-agent-architecture.svg)

Native LangGraph design, fan-out/join, evidence replay, bounded retry and independent review.

### Transitive rights intelligence

![Transitive rights intelligence](docs/creativegraph-visuals/03-rights-lineage.svg)

Bundled fictional demo: expired source license blocks two downstream campaigns.

### Creative alternative comparison

![Creative alternative comparison](docs/creativegraph-visuals/08-creative-concept-comparison.svg)

Original schematic illustrations of two campaign concepts; not actual product screenshots or Adobe-generated images.

### Campaign simulation and scenario calculator

![Campaign simulation and scenario calculator](docs/creativegraph-visuals/04-campaign-simulation.svg)

Bundled example results and calculator defaults; static GitHub equivalent of the interactive chat calculator.

### Enterprise brand migration

![Enterprise brand migration](docs/creativegraph-visuals/05-brand-migration.svg)

Six affected assets and four campaigns in the fictional demo.

### Local verification

![Local verification](docs/creativegraph-visuals/06-verification.svg)

Historical test run: 15 passed, one skipped. Refer to the verification report and CI for current status.

### Adobe product alignment

![Adobe product alignment](docs/creativegraph-visuals/07-adobe-alignment.svg)

Subjective product-domain alignment, not an Adobe endorsement or measured market result.

## Quick start (local, no cloud credentials)

Python 3.11 or 3.12 recommended. From the extracted `creativegraph-ai` directory:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-local.txt
cp .env.example .env
set -a; source .env; set +a
uvicorn creativegraph.api:create_app --factory --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. API schema: http://127.0.0.1:8000/docs. Connect with the admin token from `.env`, select **Load fictional sample**, and run a scenario. The example tokens are public and suitable only for isolated local demonstration. Replace them with independently generated secrets before any other deployment.

To run the real native LangGraph engine, install `requirements.txt` and set `WORKFLOW_ENGINE=langgraph`. This does not silently fall back if LangGraph cannot be imported.

```bash
pip install -r requirements-dev.txt
WORKFLOW_ENGINE=langgraph uvicorn creativegraph.api:create_app --factory --host 127.0.0.1 --port 8000
python -m pytest -q
```

To start with Compose (native engine):

```bash
cp .env.example .env
# Replace tokens before shared use.
docker compose up --build
```

The data volume is persisted. The container runs as a non-root user with a read-only root filesystem. Docker build/runtime was not verified in the authoring environment.

## Demo walkthrough

1. **Inherited rights**: select `stock-01`. Its fictional source license expired yesterday. The graph identifies three assets and two campaigns, including a two-hop derivative; both campaign license checks are blocked.
2. **Brand migration**: select `brand-01`, new logo version `v3`. Six assets and four campaigns are impacted. Current metadata is evaluated against the proposed brand version.
3. **Creative replacement**: select `hero-01`, replacement `hero-02`, CTR lift 10%, conversion lift 5%, uncertainty 10 percentage points. With fictional campaign data, baseline revenue is $27,000 and scenario revenue is $31,185 (+15.5%). These are arithmetic sensitivity results, not experimentally validated predictions. The proposal is eligible for independent review.
4. **Human approval**: switch to the separate reviewer token, refresh runs, open the eligible replacement run, enter a review reason and approve. A single manual change request appears in the queue. No Adobe or other external assets are modified.
5. **Image ingestion**: admin can upload a static PNG/JPEG/WebP. The server validates and stores the bytes and returns dimensions, digest and dominant colors. Link the digest to a graph asset via `PUT /api/graph`. Uploaded image properties do not automatically certify brand compliance.

Run the examples without a server:

```bash
python -m examples.run_demo
```

See `examples/sample_results.json` for results from the included local engine. Dates in the sample are generated relative to runtime.

## Architecture

```mermaid
flowchart TD
    API[FastAPI and dashboard] --> SNAP[Versioned tenant graph snapshot]
    SNAP --> SUP[Supervisor]
    SUP --> IMP[Impact subgraph]
    IMP --> RET[GraphRAG retrieval subgraph]
    RET --> RIGHTS[Rights subgraph]
    RET --> BRAND[Brand subgraph]
    RET --> FIN[Forecast subgraph]
    RIGHTS --> JOIN[Evaluator subgraph]
    BRAND --> JOIN
    FIN --> JOIN
    JOIN -->|Replay mismatch: at most one retry| SUP
    JOIN -->|Finish| POLICY[Policy subgraph]
    POLICY --> SUMMARY[Synthesis subgraph]
    SUMMARY --> BRIEF[Optional external LLM advisory]
    SUMMARY --> RUN[Persist pinned run]
    RUN --> REVIEW[Independent human review]
    REVIEW -->|Eligible + current version + correct digest| QUEUE[Manual change queue]
```

The LangGraph graph uses an explicit join across rights, brand and forecast workers, and narrow subgraph output schemas to avoid parallel state collisions. The supervisor follows a deterministic plan; it is not an unconstrained tool-calling LLM. The optional creative advisor is separate from governance and only receives a bounded text context. No LLM can authorize a change or modify forecast calculations.

### Graph schema

Edges point from dependent to dependency:

```text
Social crop --DERIVED_FROM--> Banner --DERIVED_FROM--> Original photograph
Campaign --USES--> Banner
Asset --GOVERNED_BY--> Brand
Campaign --TARGETS--> Audience
```

The graph validator rejects duplicate IDs, invalid edge types, unknown endpoints and lineage cycles. Rights checks traverse all upstream originals of every affected campaign asset independently of the retrieval top-k, avoiding the common mistake of using an incomplete RAG context to establish policy clearance. Evidence path direction follows the original edge, even when traversed in reverse.

### Forecast method

```
clicks = impressions * clamp(CTR * (1 + CTR_lift), 0, 1)
conversions = clicks * clamp(CVR * (1 + CVR_lift), 0, 1)
revenue = conversions * order_value
ROAS = revenue / ad_spend  (undefined when spend = 0)
```

CVR is conditional on clicks; amounts are USD. Low/high values apply the supplied sensitivity range to both lift assumptions. They are not statistical confidence intervals. Revenue after ad spend is not profit (other costs are not modeled). Brand/rights reviews use no projected uplift. Forecasts for multi-asset changes do not allocate asset-specific contribution; they are campaign-level scenarios.

## API guide

| Method | Route | Role |
|---|---|---|
| GET | `/healthz` | Public health only |
| GET | `/api/me` | Any authenticated |
| POST | `/api/demo` | Admin; empty tenant only |
| GET | `/api/graph?version=1` | Any authenticated |
| PUT | `/api/graph` | Admin; expected version required |
| POST | `/api/runs` | Analyst/admin; idempotency key |
| GET | `/api/runs`, `/api/runs/{id}` | Any authenticated in tenant |
| POST | `/api/runs/{id}/review` | Independent reviewer |
| GET | `/api/audit`, `/api/outbox` | Admin/reviewer |
| POST | `/api/media` | Admin; raw raster bytes, max 5 MiB |
| GET | `/api/media/{sha}` | Any authenticated in tenant |

Example:

```bash
export TOKEN=demo-admin-change-me-00000000000000
curl -X POST http://127.0.0.1:8000/api/demo -H "Authorization: Bearer $TOKEN"
curl -X POST http://127.0.0.1:8000/api/runs \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"scenario":{"question":"Trace inherited license restrictions","target_id":"stock-01","mode":"rights_review"},"idempotency_key":"rights-demo-1"}'
```

To import a custom graph, submit `{"expected_version":0,"graph":{...}}` to `PUT /api/graph`; see the OpenAPI schema and `creativegraph/demo.py`. To update it, retrieve the latest version and supply that value. A run can pin a historical `graph_version`; historical/obsolete proposals cannot be approved against a changed graph.

## Optional integrations

### External LLM creative advisory

Disabled by default. Explicitly set `ENABLE_EXTERNAL_ADVISORY=true`, `OPENAI_API_KEY` and `OPENAI_MODEL` (a model supporting chat completions JSON output). This sends the question, evidence names/IDs, summary and policy metadata to OpenAI; obtain the organization's data-processing approval first. No raw images, tokens or entire graph are sent by the application, but questions and asset names may contain sensitive information. Output is schema-validated, evidence IDs are checked and model failures do not alter deterministic decisions. Citation entailment and model accuracy are not guaranteed. Do not use the brief as authorization or legal advice.

### Adobe Firefly Services

`creativegraph/adobe.py` implements IMS client-credentials authentication and the Firefly v3 synchronous image generation call. Credentials and entitlements must be provided by the organization through Adobe Developer Console. A manual, separately authorized example (may incur charges):

```python
from creativegraph.adobe import Firefly
result = Firefly.from_env().generate('A premium fragrance product still life, emerald and gold palette')
```

Set `ADOBE_CLIENT_ID` and `ADOBE_CLIENT_SECRET` in the environment. This adapter is not called by the workflow or dashboard and does not publish or modify assets. The user must review generated outputs. Live Adobe access is not verified; mocked transport tests check headers, URLs and request payload.

Official references: [Firefly authentication](https://developer.adobe.com/firefly-services/docs/firefly-api/getting-started/), [Firefly generate tutorial](https://developer.adobe.com/firefly-services/docs/firefly-api/guides/how-tos/firefly-generate-image-api-tutorial), [LangGraph StateGraph](https://reference.langchain.com/python/langgraph/graph/state/StateGraph).

### MCP

After installing the full requirements:

```bash
MCP_TENANT=demo CREATIVEGRAPH_DB=creativegraph.db python -m creativegraph.mcp_server
```

Run only as an operator-controlled stdio subprocess with one trusted tenant per process and appropriate filesystem permissions. Tools are `review_asset_rights` and `get_simulation`. Do not expose this stdio service as a multi-tenant network server. MCP live runtime not tested in this environment.

## Repository map

```text
creativegraph/    API, models, graph engine, workflow, policy, persistence,
                  image ingestion, Firefly, LLM advisory, MCP, sample data
web/              HTML, CSS, JavaScript dashboard (no CDN)
examples/         Executable examples and sample results
tests/            API, graph, security, media and integration tests
docs/             Architecture, verification and operational limitations
.github/          CI workflow
```

## Production readiness

This is a **production-oriented reference implementation**, not a certified or load-tested enterprise SaaS. Its local engine and HTTP API are verified. Native LangGraph, Docker, MCP and live model/Adobe calls require integration validation. Storage is SQLite/WAL with tenant-scoped SQL and static role tokens, not a distributed graph database or enterprise identity provider. GraphRAG uses lexical and graph retrieval, not pretrained multimodal embeddings; image ingestion extracts palette, not semantic visual understanding. PDF/video content extraction, C2PA signature verification, AEM/AEP/GenStudio/Workfront connectors, causal learning, live audience ingestion, automatic generation/publishing and Kafka/Kubernetes are future work. Read [operations](docs/OPERATIONS.md) and [verification](docs/VERIFICATION.md) before deployment.

## Google Ads engineering — repository-specific visual design gallery

Asset lineage and creative operations. Existing versioned DAG lineage, rights review, inherited restrictions and scenario sensitivity; adapt to Ads asset metadata without claiming policy certification. These ten diagrams describe independent conceptual proposals, not live Google integration, production deployment, measured results or affiliation.

### Adaptation strategy for the current repository

Reuse creativegraph's versioned DAG, image validation/content addressing, rights/brand specialists, scenario sensitivity and manual outbox. Add Google Ads asset, asset-group and campaign associations through a read-only adapter, not a Firefly replacement or live publishing tool.

Google integration references: [Google Ads reporting](https://developers.google.com/google-ads/api/docs/reporting/uireports) · [GA4 Data API](https://developers.google.com/analytics/devguides/reporting/data/v1) · [Merchant API](https://developers.google.com/merchant/api/guides/products/overview). These are proposed adapter contracts; live data access and field compatibility must be validated separately.

### 01. Asset genealogy DAG

![CreativeGraphAI: Asset genealogy DAG](docs/graphics/google-ads/01-system-architecture.svg)

**Concept and architecture.** Trace multi-parent derivations and downstream campaign usage; enforce acyclic lineage.

**How to read it.** Nodes are domain entities and links are proposed associations or dependencies. Components: Source image; Cropped asset; Video derivative; Asset group; Search campaign; PMax campaign.

**Step-by-step workflow:** Start from source asset and derivative IDs, follow multi-parent lineage edges to downstream asset groups and campaigns, collect shortest evidence paths and identify reuse.

**How to adapt the current repository:** Reuse existing versioned lineage DAG and digest checks; extend typed asset/campaign metadata with Google resource IDs and import provenance.

**Outputs, failure handling and validation:** Reject cycles, orphan edges and duplicate identities; test multi-parent lineage and downstream reachability.

### 02. Rights inheritance review

![CreativeGraphAI: Rights inheritance review](docs/graphics/google-ads/02-knowledge-graph.svg)

**Concept and architecture.** Channel, territory and expiration restrictions must be compatible; missing rights fail review.

**How to read it.** Branches are separate inputs or analyses that must be reconciled downstream. Components: Derived asset; Source license A; Source license B; Intersect permissions; Manual rights decision.

**Step-by-step workflow:** For each source license check validity window, channel, territory and derivative permission; intersect inherited restrictions and flag missing evidence before recommendation.

**How to adapt the current repository:** Reuse current rights specialist and graph traversal; map Ads channel association separately from independently maintained license evidence.

**Outputs, failure handling and validation:** Test expired and contradictory licenses; Google asset presence does not establish usage rights or policy approval.

### 03. Brand change blast radius

![CreativeGraphAI: Brand change blast radius](docs/graphics/google-ads/03-agent-workflow.svg)

**Concept and architecture.** A brand metadata change can affect multiple creative descendants; graph paths supply evidence.

**How to read it.** Nodes are domain entities and links are proposed associations or dependencies. Components: Updated logo; Source asset; Derived banner; Video asset; Asset group; Campaign.

**Step-by-step workflow:** Given a logo or brand metadata revision, traverse descendants to identify creative derivatives and linked campaigns, then flag policy checks requiring review.

**How to adapt the current repository:** Reuse transitive blast-radius and brand metadata validation; import read-only Ads asset associations as versioned graph edges.

**Outputs, failure handling and validation:** Test shared derivative, multi-parent path and changed graph revision; report impacted candidates without automatically replacing assets.

### 04. Creative scenario sensitivity

![CreativeGraphAI: Creative scenario sensitivity](docs/graphics/google-ads/04-data-pipeline.svg)

**Concept and architecture.** Model explicit assumptions, not actual creative uplift or auction predictions.

**How to read it.** Compare the individual criteria; cells are not numerical measurements. Components: CTR assumption; CVR assumption; Spend assumption; Revenue estimate; ROAS sensitivity; Uncertainty range.

**Step-by-step workflow:** Set explicit CTR, CVR, spend and value assumptions, compute modeled conversions/revenue and ROAS, then vary inputs to show sensitivity.

**How to adapt the current repository:** Reuse current forecasting/sensitivity engine; add optional aggregate Ads historical reference values with metric definition and source timestamp.

**Outputs, failure handling and validation:** Guard zero spend and invalid probabilities; report conditional scenarios, not actual creative uplift or auction outcomes.

### 05. Asset ingestion integrity

![CreativeGraphAI: Asset ingestion integrity](docs/graphics/google-ads/05-governance.svg)

**Concept and architecture.** Existing image validation and digests support provenance; proposed Google metadata is external.

**How to read it.** Read from left to right; preserve evidence and state across stages. Components: Raster validation; Hash content; Extract dimensions; Version lineage; Register evidence.

**Step-by-step workflow:** Validate uploaded raster format and size, hash bytes, extract dimensions/palette and create content-addressed asset record, then validate lineage before committing version.

**How to adapt the current repository:** Reuse actual image ingestion and versioned snapshot code; add Ads asset metadata as separate reference, not assumed access to original files.

**Outputs, failure handling and validation:** Test corrupt images, duplicate content, oversized uploads and mismatched digest; do not trust arbitrary remote asset URLs.

### 06. Google asset resource mapping

![CreativeGraphAI: Google asset resource mapping](docs/graphics/google-ads/06-evaluation.svg)

**Concept and architecture.** Google metadata does not establish original licensing; maintain independent evidence records.

**How to read it.** The upper row contains sources; the lower row represents mapping and analysis. Components: Ads asset metadata; Asset group linkage; Merchant Center feed; Stable asset identifiers; Lineage graph; Rights review.

**Step-by-step workflow:** Read permitted asset, asset-group and campaign relationship metadata; map stable IDs and optional approved catalog records into typed graph without assuming source-image licenses.

**How to adapt the current repository:** Add proposed Google adapter parallel to creativegraph/adobe.py, which is an Adobe Firefly boundary. Maintain independent rights records and source contracts.

**Outputs, failure handling and validation:** Validate supported resource/field combinations, duplicate associations and missing license; do not infer Google policy eligibility.

### 07. Specialist graph workflow

![CreativeGraphAI: Specialist graph workflow](docs/graphics/google-ads/07-use-case.svg)

**Concept and architecture.** Illustrates selected roles within the existing eight-subgraph design; outputs need validation.

**How to read it.** Branches are separate inputs or analyses that must be reconciled downstream. Components: Creative request; Lineage specialist; Rights specialist; Scenario specialist; Evidence evaluator.

**Step-by-step workflow:** Pin graph version, dispatch relevant lineage, rights and scenario specialists, join narrow outputs, evaluate evidence/replay, synthesize and optionally create manual review request.

**How to adapt the current repository:** Reuse existing eight-specialist LangGraph architecture; diagram illustrates selected capabilities, not replacement of other branches.

**Outputs, failure handling and validation:** Test graph revision mismatch, failed branch and malformed LLM evidence reference; fail closed before manual outbox.

### 08. License expiry timeline

![CreativeGraphAI: License expiry timeline](docs/graphics/google-ads/08-cloud-deployment.svg)

**Concept and architecture.** Inspect validity windows and downstream reuse before proposing any creative changes.

**How to read it.** Read from left to right; preserve evidence and state across stages. Components: Source license granted; Asset derived; Campaign association; License expires; Review required.

**Step-by-step workflow:** Track original license grant, derivative creation, campaign association and expiration dates. Evaluate all inherited restrictions at proposed use time.

**How to adapt the current repository:** Reuse temporal metadata and rights review; add source refresh timestamps and expiration reminders only as proposed extension.

**Outputs, failure handling and validation:** Test future-dated, expired and missing licenses; never assume an already running ad remains legally eligible.

### 09. Manual change request

![CreativeGraphAI: Manual change request](docs/graphics/google-ads/09-domain-controls.svg)

**Concept and architecture.** The existing change-request workflow does not publish to Google Ads.

**How to read it.** Read from left to right; preserve evidence and state across stages. Components: Impact finding; Version and digest check; Policy decision; Independent reviewer; Manual outbox.

**Step-by-step workflow:** Create proposal from impact findings, pin expected graph version/digest, evaluate rights and brand constraints, require independent reviewer and record manual outbox.

**How to adapt the current repository:** Reuse current governance and reviewer workflow; add proposed asset-group identifiers to review payload, not external mutation execution.

**Outputs, failure handling and validation:** Reject stale or changed payload, role conflict and duplicate decision; no Google Ads publication occurs.

### 10. Creative test fixtures

![CreativeGraphAI: Creative test fixtures](docs/graphics/google-ads/10-domain-validation.svg)

**Concept and architecture.** Evaluate lineage, inherited restrictions and consistency on synthetic assets.

**How to read it.** Compare the individual criteria; cells are not numerical measurements. Components: Multi-parent lineage; Expired license; Missing evidence; Brand metadata drift; Scenario replay; Review conflict.

**Step-by-step workflow:** Construct synthetic multi-parent assets, expired license, missing rights, brand drift, scenario replay and concurrent review cases. Validate both graph and workflow output.

**How to adapt the current repository:** Extend tests with mock Ads asset associations and optional Merchant catalog fixture; keep Firefly integration tests independent.

**Outputs, failure handling and validation:** Measure lineage recall, rights refusal, deterministic scenario consistency and approval integrity; no actual Ads performance claims.

## Meta / Facebook engineering — repository-specific visual gallery

**Meta creative lineage, rights and placement review.** Reuse versioned asset DAG, raster validation, rights/brand specialists, scenario sensitivity and independent manual outbox. Add scoped Meta ad creative and placement associations; no automatic publishing or policy certification.

Independent proposed adaptations; no live Meta integration, official affiliation, internal architecture or measured outcomes claimed. Validate API version, app review, permissions and platform terms before implementing.

### 01. Creative variant lineage graph

![CreativeGraphAI: Creative variant lineage graph](docs/graphics/meta-facebook/01-creative-variant-lineage-graph.svg)

**Concept and step-by-step workflow:** Trace source assets through derivatives and ad creative associations, preserving content digest and lineage. Identify reuse across placements.

**Diagram reading guide:** Source image → Feed crop; Source image → Story variant; Source image → Reels concept; Feed crop → Ad creative; Story variant → Ad creative; Reels concept → Ad creative; Ad creative → Campaign. Arrows indicate proposed processing or dependency relationships, not proof of causality.

**How to adapt the current repository:** Extend existing DAG with source-qualified Meta creative/ad IDs and placement associations; keep original asset evidence separate.

**Expected outputs, failure handling and validation:** Reject cycles and missing parents; placement association does not prove rights.

### 02. Derivative rights intersection

![CreativeGraphAI: Derivative rights intersection](docs/graphics/meta-facebook/02-derivative-rights-intersection.svg)

**Concept and step-by-step workflow:** Intersect inherited licensing permissions across image/audio components; verify validity and channel scope at proposed publication time.

**Diagram reading guide:** Proposed creative → Source image rights; Proposed creative → Music rights; Source image rights → Territory and channel review; Music rights → Territory and channel review. Arrows indicate proposed processing or dependency relationships, not proof of causality.

**How to adapt the current repository:** Reuse rights specialist and multi-parent lineage traversal; add explicit audio/creator-license metadata as proposed extension.

**Expected outputs, failure handling and validation:** Expired or missing license denies recommendation; no Meta eligibility certification.

### 03. Brand revision impact graph

![CreativeGraphAI: Brand revision impact graph](docs/graphics/meta-facebook/03-brand-revision-impact-graph.svg)

**Concept and step-by-step workflow:** Propagate brand change through known creative descendants and ad-set associations; identify impacted review cases.

**Diagram reading guide:** Updated brand asset → Feed creative; Updated brand asset → Reels derivative; Updated brand asset → Story derivative; Feed creative → Ad set; Reels derivative → Ad set; Story derivative → Ad set; Ad set → Review case. Arrows indicate proposed processing or dependency relationships, not proof of causality.

**How to adapt the current repository:** Reuse transitive blast-radius analysis and versioned graph; import read-only ad creative mappings.

**Expected outputs, failure handling and validation:** No automatic replacement or publishing; test shared derivatives and stale graph.

### 04. Placement asset ingestion

![CreativeGraphAI: Placement asset ingestion](docs/graphics/meta-facebook/04-placement-asset-ingestion.svg)

**Concept and step-by-step workflow:** Validate real uploaded file, derive digest and metadata, register source/derivative edges, then associate permitted Meta creative metadata.

**Diagram reading guide:** Validate raster → Content hash → Extract dimensions → Record variant lineage → Register ad reference. Arrows indicate proposed processing or dependency relationships, not proof of causality.

**How to adapt the current repository:** Reuse image ingestion and versioned snapshots; add explicit placement-spec checks verified against current docs before implementation.

**Expected outputs, failure handling and validation:** Corrupt file, missing evidence or mismatched digest rejects import.

### 05. Creative fatigue what-if

![CreativeGraphAI: Creative fatigue what-if](docs/graphics/meta-facebook/05-creative-fatigue-what-if.svg)

**Concept and step-by-step workflow:** Apply explicit input assumptions and sensitivity ranges to compare hypothetical placement creative outcomes. Observed reporting is separate from model.

**Diagram reading guide:** Independent dimensions: Frequency assumption; CTR assumption; CVR assumption; Spend; Placement mix; Modeled ROAS. No measured values are implied.

**How to adapt the current repository:** Reuse forecasting engine; introduce Meta aggregate creative report reader and placement parameters.

**Expected outputs, failure handling and validation:** No claim of measured creative lift or proprietary ranking behavior; validate zero spend and probability bounds.

### 06. Creative review specialist branches

![CreativeGraphAI: Creative review specialist branches](docs/graphics/meta-facebook/06-creative-review-specialist-branches.svg)

**Concept and step-by-step workflow:** Run selected specialist analyses on one revision; collect outputs and verify citations and restrictions before proposal.

**Diagram reading guide:** Pinned creative graph → Lineage analysis; Pinned creative graph → Rights analysis; Pinned creative graph → Brand and scenario review; Lineage analysis → Evaluator; Rights analysis → Evaluator; Brand and scenario review → Evaluator. Arrows indicate proposed processing or dependency relationships, not proof of causality.

**How to adapt the current repository:** Reuse native eight-subgraph architecture and fail-closed evaluator; add Meta creative context fields.

**Expected outputs, failure handling and validation:** Missing required specialist or rights evidence fails review; optional model cannot override it.

### 07. Ad creative reference mapping

![CreativeGraphAI: Ad creative reference mapping](docs/graphics/meta-facebook/07-ad-creative-reference-mapping.svg)

**Concept and step-by-step workflow:** Fetch permitted ad creative and ad metadata, normalize account/resource IDs, map to independently owned asset hashes and preserve association provenance.

**Diagram reading guide:** Marketing API metadata → Asset identity map → Placement association → Versioned evidence → Manual proposal. Arrows indicate proposed processing or dependency relationships, not proof of causality.

**How to adapt the current repository:** Add separate read-only adapter alongside creativegraph/adobe.py; do not repurpose Firefly API.

**Expected outputs, failure handling and validation:** Test missing source assets and unsupported breakdowns; no claim of access to original media.

### 08. Creative lifecycle and audit

![CreativeGraphAI: Creative lifecycle and audit](docs/graphics/meta-facebook/08-creative-lifecycle-and-audit.svg)

**Concept and step-by-step workflow:** Bind reviewed change to current graph revision, asset digest and rights state. Invalidate approval after relevant change.

**Diagram reading guide:** Variant registered → Rights validated → Scenario reviewed → Independent decision → Manual export. Arrows indicate proposed processing or dependency relationships, not proof of causality.

**How to adapt the current repository:** Reuse independent review and manual outbox; add Meta proposal schema without live mutation.

**Expected outputs, failure handling and validation:** Test expired license, stale revision and duplicate approval; no automatic ad publication.

Official references: [Marketing API](https://developers.facebook.com/docs/marketing-api/) · [Graph API](https://developers.facebook.com/docs/graph-api/overview/) · [Meta developer docs](https://developers.facebook.com/docs/).

## Microsoft / Azure engineering — repository-specific visual gallery

**Microsoft Advertising asset lineage and brand governance.** Reuse versioned DAG, image validation, rights and brand checks, scenario sensitivity and manual outbox. Add scoped campaign/asset metadata and proposed Azure Blob Storage asset references, not live publishing.

Independent proposed adaptations; no claim of live Microsoft integration, internal architecture, certification or measured results.

### 01. Asset group lineage graph

![CreativeGraphAI: Asset group lineage graph](docs/graphics/microsoft-azure/01-asset-group-lineage-graph.svg)

**Concept and step-by-step workflow:** Trace source-to-derivative lineage and campaign associations; preserve digest and revision, identify shared asset dependencies. Associations describe use, not permission.

**Diagram reading guide:** Source asset → Search image variant; Source asset → PMax asset variant; Search image variant → Asset group; PMax asset variant → Asset group; Asset group → Campaign association. Arrows describe proposed processing/dependencies, with branching semantics explained above.

**How to adapt the current repository:** Extend existing creative DAG with Microsoft Advertising asset group/resource IDs and source-qualified metadata; keep ownership evidence separate.

**Expected outputs, failure handling and validation:** Reject cycles and missing parents; no claim of API access to original asset bytes.

### 02. Rights and brand review

![CreativeGraphAI: Rights and brand review](docs/graphics/microsoft-azure/02-rights-and-brand-review.svg)

**Concept and step-by-step workflow:** Inspect inherited source rights and brand restrictions, intersect allowed scope and validity, require independent review for unresolved conflict.

**Diagram reading guide:** Derivative candidate → Source license; Derivative candidate → Brand metadata; Source license → Restriction intersection; Brand metadata → Restriction intersection; Restriction intersection → Reviewed result. Arrows describe proposed processing/dependencies, with branching semantics explained above.

**How to adapt the current repository:** Reuse rights/brand specialists and multi-parent DAG traversal; add channel/territory/license metadata independently of Advertising reports.

**Expected outputs, failure handling and validation:** Missing or expired license fails review; no official Microsoft ad approval certification.

### 03. Blob-backed asset ingestion

![CreativeGraphAI: Blob-backed asset ingestion](docs/graphics/microsoft-azure/03-blob-backed-asset-ingestion.svg)

**Concept and step-by-step workflow:** Validate raster and size, hash bytes, persist versioned authorized object reference, register lineage and promote snapshot after consistency checks.

**Diagram reading guide:** Authorized image → Validate raster and digest; Validate raster and digest → Versioned blob reference; Versioned blob reference → Lineage record; Lineage record → Graph promotion. Arrows describe proposed processing/dependencies, with branching semantics explained above.

**How to adapt the current repository:** Reuse image validation/content-addressed ingestion; add Azure Blob Storage adapter with private access and retention policy, not arbitrary public URL ingestion.

**Expected outputs, failure handling and validation:** Corrupt image, mismatched digest or missing object denies import; test replay.

### 04. Asset replacement blast radius

![CreativeGraphAI: Asset replacement blast radius](docs/graphics/microsoft-azure/04-asset-replacement-blast-radius.svg)

**Concept and step-by-step workflow:** Traverse descendants and campaign associations to identify impacted definitions after source-brand revision; deduplicate affected groups and check rights.

**Diagram reading guide:** Brand revision → Derived Search asset; Brand revision → Derived PMax asset; Derived Search asset → Affected asset groups; Derived PMax asset → Affected asset groups; Affected asset groups → Review case. Arrows describe proposed processing/dependencies, with branching semantics explained above.

**How to adapt the current repository:** Reuse graph blast-radius and versioned brand validation; add permitted read-only campaign asset associations.

**Expected outputs, failure handling and validation:** No automatic asset replacement; stale graph invalidates review.

### 05. Creative performance scenario

![CreativeGraphAI: Creative performance scenario](docs/graphics/microsoft-azure/05-creative-performance-scenario.svg)

**Concept and step-by-step workflow:** Calculate hypothetical outcomes from explicit CTR/CVR/spend assumptions and sweep ranges, compare modeled ROAS. Historical reports remain separate observations.

**Diagram reading guide:** Pinned creative set → CTR assumption; Pinned creative set → Conversion assumption; CTR assumption → Spend and value model; Conversion assumption → Spend and value model; Spend and value model → Sensitivity output. Arrows describe proposed processing/dependencies, with branching semantics explained above.

**How to adapt the current repository:** Reuse forecasting and sensitivity engine; add Microsoft Reporting adapter and normalized creative-level metrics only where supported.

**Expected outputs, failure handling and validation:** Reject invalid probabilities and zero-denominator metrics; no measured lift or internal bidding model.

### 06. Creative review and validation

![CreativeGraphAI: Creative review and validation](docs/graphics/microsoft-azure/06-creative-review-and-validation.svg)

**Concept and step-by-step workflow:** Bind change proposal to exact version and asset digest, validate restrictions and independent role, record manual export and replay audit.

**Diagram reading guide:** Cited proposal → Rights and digest checks; Rights and digest checks → Reviewer decision; Reviewer decision → Manual outbox; Manual outbox → Audit replay. Arrows describe proposed processing/dependencies, with branching semantics explained above.

**How to adapt the current repository:** Reuse governance and manual outbox; attach Microsoft resource references without implementing publication.

**Expected outputs, failure handling and validation:** Test stale revision, expired license and duplicate decision; no live ad write.

References: [Microsoft Advertising report types](https://learn.microsoft.com/en-us/advertising/guides/report-types) · [Customer Insights](https://learn.microsoft.com/en-us/dynamics365/customer-insights/) · [Microsoft Graph](https://learn.microsoft.com/en-us/graph/overview).

## Netflix engineering — repository-specific visual gallery

**Netflix-inspired promotional artwork intelligence and media lineage.** Reuse versioned asset DAG, content-addressed raster ingestion, rights and brand specialists, sensitivity engine and manual approval/outbox.

These are independent proposed adaptations informed by public engineering writing, not internal Netflix architectures, private data access, deployed integrations or measured results. All examples use fictional or appropriately licensed data.

### 01. Title artwork genealogy

![CreativeGraphAI: Title artwork genealogy](docs/graphics/netflix/01-title-artwork-genealogy.svg)

**Concept and step-by-step architecture:** Trace source media through extracted still and designed artwork to approved display canvas; preserve digest, timecode and inherited constraints.

**Diagram reading guide:** Authorized title master → Scene still; Scene still → Key art derivative; Key art derivative → Display canvas; Authorized title master → Rights evidence; Rights evidence → Display canvas. Arrows show proposed processing dependencies; the workflow explains conditions and joins.

**How to adapt the current repository:** Extend current creative DAG with title, scene timecode and canvas relationships; actual frame extraction is a new adapter, not implemented raster ingestion.

**Expected outputs, failure handling and validation:** Reject missing parent and expired rights; association is not publication permission.

### 02. Authentic moment candidate selection

![CreativeGraphAI: Authentic moment candidate selection](docs/graphics/netflix/02-authentic-moment-candidate-selection.svg)

**Concept and step-by-step architecture:** Filter poor technical quality and identify representative moments, then suppress visually redundant frames before editorial review. No score overrides rights.

**Diagram reading guide:** Authorized scene frames → Technical quality filter; Authorized scene frames → Narrative relevance; Technical quality filter → Visual deduplication; Narrative relevance → Visual deduplication; Visual deduplication → Editorial shortlist. Arrows show proposed processing dependencies; the workflow explains conditions and joins.

**How to adapt the current repository:** Reuse image validation and asset metadata; add scene-boundary and similarity features via optional media embedding adapter, store candidate evidence in graph.

**Expected outputs, failure handling and validation:** Test near-duplicate frames, misleading scene and missing timecode; no AVA implementation parity.

### 03. Query-aware creative variants

![CreativeGraphAI: Query-aware creative variants](docs/graphics/netflix/03-query-aware-creative-variants.svg)

**Concept and step-by-step architecture:** Rank only eligible variants associated with retrieved title, using explicit context and asset characteristics; default to approved fallback if unavailable.

**Diagram reading guide:** Title artwork set → Variant scoring; Search context → Variant scoring; Rights and maturity constraints → Variant scoring; Variant scoring → Approved preview. Arrows show proposed processing dependencies; the workflow explains conditions and joins.

**How to adapt the current repository:** Reuse brand/rights gates and graph retrieval; add deterministic contextual variant scorer and versioned feature contract.

**Expected outputs, failure handling and validation:** Test incorrect title association and unauthorized variant; no private member signals.

### 04. Artwork change blast radius

![CreativeGraphAI: Artwork change blast radius](docs/graphics/netflix/04-artwork-change-blast-radius.svg)

**Concept and step-by-step architecture:** Traverse descendants of changed source and identify affected placements, deduplicate shared derivatives and invalidate dependent approvals.

**Diagram reading guide:** Revised master asset → Localized art; Revised master asset → Device-specific crop; Localized art → Affected title canvases; Device-specific crop → Affected title canvases; Affected title canvases → Re-review queue. Arrows show proposed processing dependencies; the workflow explains conditions and joins.

**How to adapt the current repository:** Reuse transitive blast-radius analysis, immutable snapshots and review ledger; add title/canvas association metadata.

**Expected outputs, failure handling and validation:** No automatic image replacement or publication; stale approval denied.

### 05. Creative experiment sensitivity

![CreativeGraphAI: Creative experiment sensitivity](docs/graphics/netflix/05-creative-experiment-sensitivity.svg)

**Concept and step-by-step architecture:** Evaluate hypothetical engagement under explicit assumptions and compare with randomized test design; observational impression association is not causal effect.

**Diagram reading guide:** Pinned artwork variants → Impression allocation assumption; Pinned artwork variants → Engagement assumption; Impression allocation assumption → Modeled outcome; Engagement assumption → Modeled outcome; Modeled outcome → Experiment proposal. Arrows show proposed processing dependencies; the workflow explains conditions and joins.

**How to adapt the current repository:** Reuse sensitivity engine with title artwork experiment parameters rather than ad ROAS; add guardrails for diversity and quality.

**Expected outputs, failure handling and validation:** No measured Netflix engagement lift; require controlled evaluation.

### 06. Asset license and delivery review

![CreativeGraphAI: Asset license and delivery review](docs/graphics/netflix/06-asset-license-and-delivery-review.svg)

**Concept and step-by-step architecture:** Check source/derivative rights and scope, bind exact asset and display purpose to review, record manual export only after independent approval.

**Diagram reading guide:** Exact asset digest → Independent reviewer; Inherited license → Independent reviewer; Territory and canvas → Independent reviewer; Independent reviewer → Manual delivery. Arrows show proposed processing dependencies; the workflow explains conditions and joins.

**How to adapt the current repository:** Reuse rights specialists and manual outbox; add media title version and localization metadata, never upload to Netflix.

**Expected outputs, failure handling and validation:** Test license expiration and changed digest; no official certification.

Public inspiration: [Netflix Technology Blog](https://netflixtechblog.com/ava-discovery-view-surfacing-authentic-moments-b8cd145491cc). The reference describes Netflix's published work; the diagrams above are original application proposals for this repository.
