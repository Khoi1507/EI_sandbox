# EI Sandbox — Architecture (Current + Proposed)

This document explains the Effort Intelligence (EI) sandbox in `ei_sandbox/` at **maximum breadth** (everything that exists in the folder) and **maximum depth**, with an emphasis on **HOW the system actually runs** (control flow, heuristics, scoring, and extension recipes).

It covers:

- The **current runnable demo pipeline** (JSON → `ActivityEvent` → `WorkBlock` → inference → web demo).
- The **web demo surface area** (APIs, caching, timeline, coverage, financial rollups).
- The **dataset + schema tooling** that makes the sandbox reproducible.
- The **human-in-loop + learning** pieces.
- The **“production-grade” inference track** (`production_inference_engine.py`) that sits alongside the rule-based engine.

This doc is intentionally written like an operator runbook:

- **What to run** to reproduce the demo.
- **What data structures are mutated** at each stage.
- **What signals contribute** to inference and how confidence is calculated.
- **Where to change things** (and what breaks if you don’t).

---

## 0) Top-level mental model

EI in this sandbox is a *closed-loop reconstruction + classification system*:

1. **Ingest** multi-system event streams (Slack/GitHub/ClickUp/Calendar/Docs/etc.) as raw JSON.
2. **Normalize** into a single canonical primitive: `ActivityEvent`.
3. **Reconstruct** the day into time-bounded sessions: `WorkBlock`.
4. **Infer** project/client/work-type + confidence per WorkBlock.
5. **Surface** the result in a demo UI (Flask + static frontend) with coverage + economics.
6. (Optional/Next) **Human-in-loop corrections** + alias learning → improves inference.
7. (Proposed/Parallel) **ProductionInferenceEngine** provides an upgrade path: cache → embeddings → ML → LLM fallback → Bayesian fusion.

### 0.1 Quickstart: how to run the demo (local)

The fastest path to “see EI working” is the Flask demo.

1. Run the web demo entrypoint.
2. Hit `POST /api/run-pipeline`.
3. Use `/api/personas` and `/api/persona/<person_id>?date=YYYY-MM-DD` to see detailed timelines.

**Key operational detail:** `web_demo.py` explicitly resets `pipeline.raw_events`, `pipeline.activity_events`, `pipeline.workblocks`, and `pipeline.personas` before each run. If you’re debugging “why did my change not show up?”, confirm you’re not reading cached data from `demo_cache`.

### 0.2 Dataflow invariants (how state moves)

The authoritative “moving parts” are the four lists owned by `EIPipeline`:

- `raw_events`: raw JSON dicts loaded from `dataset_by_system/*_events.json`
- `activity_events`: parsed `ActivityEvent` objects returned by `ParserFactory.parse_event()`
- `workblocks`: segmented `WorkBlock` objects created by `WorkBlockEngine.segment_into_workblocks()`
- `personas`: `Person` objects loaded from metadata/index/defaults

If one of these is empty, everything downstream becomes misleading. When debugging, treat these as the four checkpoints.

---

## 1) Primary entry points

### 1.1 Web demo entrypoint — `web_demo.py`

- Starts a Flask server.
- Instantiates `EIPipeline(dataset_dir=r"dataset_by_system")`.
- Main demo endpoint:
  - `POST /api/run-pipeline`
    - resets pipeline state
    - runs:
      - `pipeline.load_dataset()`
      - `pipeline.normalize_events()`
      - `pipeline.segment_into_workblocks()`
      - `pipeline.infer_projects()`
      - `pipeline.generate_insights()`
    - returns summary + results to the frontend.

**Important:** `web_demo.py` is not a thin wrapper. It implements additional analytics and UI payload shaping:

- `demo_cache` caching
- timeline construction including **unobserved blocks** (gaps)
- per-person day analysis + breakdowns
- financial rollups using rate cards
- executive endpoints (`/api/executive/*`)

### 1.2 Orchestrator class — `ei_pipeline.py`

Defines `class EIPipeline` which is the glue layer between stages.

Core stage methods:

- `load_dataset()`
- `normalize_events()`
- `segment_into_workblocks()`
- `infer_projects()`
- `generate_insights()` (mostly console-oriented; web_demo formats most structured payloads)
- `run_full_pipeline()` convenience runner

### 1.3 Exact control flow (how the runnable demo executes)

The current runnable demo’s authoritative order is:

1. `EIPipeline.load_dataset()`
2. `EIPipeline.normalize_events()`
3. `EIPipeline.segment_into_workblocks()`
4. `EIPipeline.infer_projects()`
5. `web_demo.py` builds UI payloads (timeline, coverage, financials)

Operationally, the pipeline is *not* “functional” (pure); it mutates `self.raw_events`, `self.activity_events`, `self.workblocks`, and `self.personas` in place.

---

## 2) Data model (canonical objects)

All core dataclasses + enums live in `models.py`.

### 2.1 Enums

- `SystemType`: `SLACK`, `GITHUB`, `GITLAB`, `CLICKUP`, `FIGMA`, `HUBSPOT`, `GOOGLE_CALENDAR`, `GOOGLE_DOCS`, `NOTION`, `EXCEL`, `XERO`
- `ActivityType`: `COMMUNICATION`, `CODE_COMMIT`, `CODE_REVIEW`, `TASK_UPDATE`, `DESIGN_WORK`, `DOCUMENT_EDIT`, `MEETING`, `CRM_UPDATE`, `FINANCIAL_WORK`, `UNKNOWN`
- `WorkType`: `BILLABLE_CLIENT`, `NON_BILLABLE_CLIENT`, `INTERNAL_OPERATIONS`, `INTERNAL_COLLABORATION`, `INTERNAL_DEVELOPMENT`, `BUSINESS_DEVELOPMENT`, `LEARNING`, `REWORK`, `COORDINATION_OVERHEAD`, `UNKNOWN`

### 2.2 Core entities

- `Person` (persona)
- `Client`, `Project` (used by inference)

### 2.3 Event primitive

- `ActivityEvent`
  - `person_id`, `timestamp`, `system`, `activity_type`, `metadata`, etc.
  - Concept: “metadata-only digital exhaust” unified into one schema.

### 2.4 Session primitive

- `WorkBlock`
  - a time-bounded session reconstructed from events
  - includes inferred fields: `project_id`, `client_id`, `work_type`, `confidence`, and other computed characteristics (e.g., context switching)

### 2.5 UI colors

`models.py` also defines UI-oriented mapping:

- `WORK_TYPE_COLORS`
- `BILLABLE_TYPE_COLORS`
- helpers `get_work_type_color()`, `get_billable_category_color()`

---

## 3) Raw dataset formats and where data comes from

### 3.1 Raw events

The runnable demo expects system files under:

- `dataset_by_system/<system>_events.json`

The dataset loader supports two file shapes:

- `list[dict]` (newer)
- `{ "events": list[dict] }` (older)

Each raw event is expected to include, at minimum:

- `id`
- `person_id`
- `timestamp` (ISO string)
- `unix_timestamp`
- `system` (string key used by `ParserFactory`)
- one of:
  - `data` (preferred)
  - `vendor_payload` (accepted; mapped to `data` during parsing)
  - `ei_normalized` (accepted; bypasses system-specific parsing)

**How this matters:** if you add a new system and your events do not include `system`, the parser will default to `GenericParser(SystemType.SLACK, ActivityType.UNKNOWN)` and your downstream inference will be weak because hint extraction won’t trigger.

`EIPipeline.load_dataset()` attempts to load personas from:

1. `dataset_expanded/metadata/personas.json` (preferred)
2. `dataset_by_system/dataset_index.json` (fallback)
3. built-in defaults (if neither exists)

### 3.2 Expanded dataset generation

The folder contains dataset generation utilities:

- `generate_expanded_dataset.py`
- `enhanced_dataset_generator.py`

These are important for breadth:

- the sandbox can be self-contained and reproducible with synthetic data
- metadata (clients/projects/personas) can be generated or loaded

**How to choose which metadata is used at runtime:**

1. `dataset_expanded/metadata/personas.json` (preferred)
2. `dataset_by_system/dataset_index.json` (fallback)
3. hardcoded defaults inside `EIPipeline.load_dataset()`

If your UI is showing an unexpected role/team, it’s almost always because the code is falling through to defaults.

---

## 4) Normalization stage (`parsers.py`)

### 4.1 Parser factory

`ParserFactory` selects a parser based on `raw_event["system"]`.

Implemented parsers include:

- `SlackParser`
- `GitHubParser`
- `GitLabParser`
- `ClickUpParser`
- `FigmaParser`
- `NotionParser`
- `GenericParser` for:
  - `google_calendar`, `google_docs`, `hubspot`, `excel`, `xero`

### 4.1.1 How normalization actually runs (exact branching)

`ParserFactory.parse_event(raw_event)` selects one of three parsing modes:

1. **Pre-normalized mode**: if `raw_event["ei_normalized"]` is a dict
   - bypasses system parsers and instantiates `ActivityEvent(...)` directly
   - converts `timestamp` to local-naive datetime (see timezone handling)
2. **Vendor payload mode**: if raw event has no `data` but has `vendor_payload`
   - creates a shallow copy and sets `data = vendor_payload`
   - then calls the system parser
3. **Standard mode**: calls the system parser with `raw_event["data"]`

If you see “Normalized: X events” but your hint extraction is empty, check that your events are *not* unintentionally going through mode (1) with empty metadata.

### 4.2 Multi-format ingest (important)

`ParserFactory.parse_event()` supports multiple upstream shapes:

- **Pre-normalized** mode: `raw_event["ei_normalized"]` (dict)
- **Vendor payload** mode: `raw_event["vendor_payload"]` mapped into `data`
- **Standard** mode: `raw_event["data"]`

### 4.3 Hint extraction + demo labels

`ParserFactory.parse_event()` also adds inference hints:

- In demo/synthetic data, `raw_event["labels"]` are converted into **metadata hints** (not directly assigned as truth).
- In production-like events, it attempts to extract hints from vendor payload fields (repo/channel/file/meeting title/company name etc.) and stores them under `metadata['extracted_hints']`.

**Design intent:** normalization is not only schema conversion; it also performs *hint harvesting* for downstream inference.

### 4.4 How hints flow end-to-end (critical path)

There are two *distinct* hint channels (they serve different purposes):

1. **Demo labels** (`raw_event["labels"]`)
   - stored as metadata fields:
     - `project_hint`
     - `client_hint`
     - `work_type_hint`
   - these are treated as “validation truth” by `InferenceEngine` (it logs match/mismatch and may boost confidence)

2. **Production hints** (derived from event content)
   - stored as `activity_event.metadata['extracted_hints'] = [...]`
   - examples: repo name, ClickUp list/folder, Slack channel, meeting title
   - these drive the actual matching logic (`_extract_metadata_hints()` → fuzzy/regex/semantic matching)

If you’re adding a new integration, getting `extracted_hints` right is often more important than perfect schema mapping.

---

## 5) WorkBlock segmentation stage (`workblock_engine.py`)

### 5.1 Core algorithm

`WorkBlockEngine.segment_into_workblocks(events, person_id)`:

1. sort events by time
2. filter by person
3. scan sequentially and break sessions by:
   - time gap exceeding a threshold
   - max block duration
4. create `WorkBlock` objects with computed characteristics

### 5.1.1 What gets dropped (important)

Blocks shorter than `min_block_minutes` are **discarded** inside `_create_workblock()`.

This is a major “why is EI missing time?” gotcha: short bursts of work disappear unless the block survives long enough to cross the `min_block_minutes` threshold.

### 5.2 Key parameters

`WorkBlockEngine.__init__` sets:

- `min_block_minutes`
- `max_block_minutes`
- `session_gap_minutes`
- `deep_work_threshold_minutes`

There is also **context-aware gap logic**: if adjacent events appear to stay on the same project, the gap threshold can be extended.

**How the gap extension is implemented:** during scanning, the engine checks `hasattr(last_event, 'project_id')` and `hasattr(event, 'project_id')`. If both exist and match, it uses `gap_threshold = 40` minutes. This only helps if upstream events have `project_id` populated (which is uncommon pre-inference). In the current pipeline, most events do not have `project_id` until after inference, so treat this as “future-facing” unless you supply `ei_normalized.project_id`.

### 5.3 Derived properties

During block creation, the engine computes features that matter to EI physics:

- `systems_used`
- `context_switches`
- `primary_system`, `primary_activity`
- deep work vs fragmentation characteristics (heuristics)

### 5.3.1 Deep work and fragmentation heuristics (exact rules)

Inside `_create_workblock()`:

- `is_deep_work` is true when:
  - `duration_minutes >= deep_work_threshold_minutes`
  - `context_switches <= 8`
  - `len(set(systems_used)) <= 4`
  - `primary_activity_percentage > 0.6`

- `is_fragmented` is true when either:
  - `switches_per_hour > 20` and `len(set(systems_used)) > 6` and **no sustained focus** window, or
  - `disruptive_switches > 5` (cross-project switches; requires event-level project IDs)

**How to tune these:** adjust the thresholds in `WorkBlockEngine.__init__` and the boolean conditions in `_create_workblock()`. If you only change init params but not the boolean conditions, fragmentation/deep-work classification may still feel wrong.

### 5.4 Workday analysis

`WorkBlockEngine` is also used by `web_demo.py` to analyze workdays and construct timeline-level insights.

`analyze_workday()` computes meeting burden with `_analyze_meeting_load()` by:

- filtering blocks where `primary_activity == ActivityType.MEETING`
- computing `meeting_percentage = meeting_minutes / total_work_minutes`
- mapping to statuses: `OVERLOADED`, `HIGH`, `MODERATE`, `LOW`

---

## 6) Inference stage (current engine) — `inference_engine.py`

### 6.1 What it does

`InferenceEngine` assigns to each WorkBlock:

- `project_id`
- `client_id`
- `work_type`
- `confidence`

### 6.1.1 How inference gets applied to the pipeline

`EIPipeline.infer_projects()` calls:

- `InferenceEngine.apply_inference_to_workblocks(self.workblocks)`

That method iterates workblocks and for each block:

1. calls `infer_project(wb, previous_workblocks=previous_workblocks[-3:])`
2. updates `wb.project_id`, `wb.client_id`, `wb.work_type`, `wb.confidence`
3. sets `wb.billable_minutes` based on `work_type`

**Critical invariant:** the “temporal context” boost depends on the *iteration order* of `workblocks`. If your list is not sorted by time (and in the current pipeline it can be “grouped by persona”), temporal boosting may be noisy.

### 6.2 Sources of truth for project patterns

Project mapping is driven by:

- code defaults / dataset-generated project lists
- `config/project_repos.yaml`

That YAML is not only repo mapping. It functions as a lightweight registry:

- project metadata (status, budget hours)
- primary repo
- aliases
- auto-discovered entries

### 6.2.1 How patterns are built from YAML (exact transformation)

`_load_project_patterns_from_config()` loads `config/project_repos.yaml` and produces `patterns_dict[project_id]` containing:

- `primary_repo`
- every entry in `aliases`
- every entry in `auto_discovered`
- plus variations of the project id:
  - `project_id`
  - `project-id`
  - `project id`

Downstream, these strings are treated as matchable “patterns” against metadata hints.

### 6.3 “Optional ML” hooks

`inference_engine.py` includes optional imports with graceful fallbacks:

- `ActivityClassifier`
- `ReworkDetector`
- `ConfidencePredictor`

These modules exist in `ei_sandbox/` (lightweight versions). The engine is built so the sandbox can run with or without heavier dependencies.

### 6.4 How inference scoring works (signals → contributions → confidence)

The core pattern is:

- each signal appends to `signals` for explainability
- each signal may append a `(score, weight)` tuple to `contributions`
- confidence is computed as a weighted average:
  - `confidence = sum(score * weight) / sum(weight)`
  - capped at `1.0`

Important “HOW” details:

- **Metadata hints → project match**
  - `_extract_metadata_hints()` aggregates:
    - `metadata['extracted_hints']` (preferred)
    - plus normalized field values like `repository`, `file_name`, `task_name`, etc.
  - matching scans *all hints × all projects × all patterns*
  - it uses:
    - fuzzy matching (`fuzz.ratio >= 80`) with aggressive boosting for near/exact matches
    - regex word-boundary matching as a fallback
    - semantic similarity when enabled

- **Temporal context**
  - if the inferred `project_id` appears in the last 3 workblocks, confidence gets boosted (+15% or +30% via contributions)

- **Work type classification**
  - `_classify_by_activity()` can be ML-based (if model loads) or a rule-based keyword map
  - there are additional “defaulting” rules:
    - client project implies billable unless overridden

- **Ground truth labels**
  - labels are stored on events as metadata hints, but inference does not “return early”
  - it compares predicted vs ground truth and may boost confidence if correct

- **Human review threshold**
  - `requires_review = confidence < 0.5`

---

## 7) Inference stage (proposed / parallel track) — `production_inference_engine.py`

This file defines a separate engine:

- `ProductionInferenceEngine`
- its own `InferenceResult` dataclass

It represents a broader “production-grade” direction:

1. cache lookup
2. embeddings semantic search (if installed)
3. ML classifier ensemble (if installed)
4. LLM fallback (if configured)
5. Bayesian confidence fusion

**Important:** this is currently a *parallel track* and is not the same object as `InferenceEngine` used by `EIPipeline`.

If you want to evolve the sandbox toward production, the integration work is:

- wire `EIPipeline` to choose between `InferenceEngine` vs `ProductionInferenceEngine`
- define compatibility rules for returning fields into `WorkBlock`

---

## 8) Web layer (demo UI) — `web_demo.py` + `templates/` + `static/`

### 8.1 Backend

`web_demo.py` provides endpoints for:

- run pipeline
- list personas
- persona deep-dive and timeline
- executive summaries

It also performs:

- caching (`demo_cache`)
- financial metrics via rate cards
- coverage computation (observed vs unobserved)

### 8.1.1 How “unobserved time” is computed (coverage mechanics)

The demo UI shows *observed WorkBlocks* plus synthetic “gap blocks” to represent time with no events.

Mechanism:

1. `web_demo.py` converts WorkBlocks into `observed_blocks` with `start_dt` and `end_dt`
2. it defines a day window:
   - `day_start = 08:00`, `day_end = 20:00`
3. `_build_unobserved_blocks(person_id, day_start, day_end, observed_blocks, min_gap_minutes=15)` creates additional blocks where gaps exceed the threshold
4. coverage is computed as:
   - `total_window_minutes = observed_minutes + unobserved_minutes`
   - `coverage_percent = observed_minutes / total_window_minutes * 100`

If you want “coverage” to include a different day window, this is the function to change.

### 8.1.2 How financials are computed (rate cards)

The demo uses a local in-memory `RATE_CARDS` dict.

- revenue is based on `billable_minutes` and `bill_rate`
- cost is based on `total_minutes` and `cost_rate`
- margin is `revenue - cost`

**Important:** billable minutes are set by the inference stage (`apply_inference_to_workblocks`). If your margin numbers look wrong, the first place to check is whether blocks are being labeled `WorkType.BILLABLE_CLIENT`.

### 8.2 Frontend

- `templates/index.html` is the main page.
- `static/` contains JS/CSS bundles for:
  - timeline rendering (including enhanced timeline)
  - executive views
  - helper utilities and styling

The frontend expects rich payloads and does non-trivial rendering, not just “dump JSON”.

---

## 9) Human-in-loop + learning loop

### 9.1 Documentation

- `HUMAN_IN_LOOP_COMPLETE.md` describes the human review loop in depth.

### 9.2 Code

- `alias_learner.py` provides a learning mechanism for alias mappings (turning corrections into durable mapping rules).

In a production design, human-in-loop is not optional: low-confidence blocks become a review queue, and confirmed corrections become:

- alias updates (project↔repo / project↔keywords)
- improved priors per person
- training data for ML classifiers

---

## 10) Tooling, scripts, and quality checks

### 10.1 Scripts

Located under `scripts/`:

- `discover_repos.py` — scan dataset for unknown repo names, suggest mappings
- `validate_vendor_payloads.py` — validate vendor payload shapes
- `migrate_add_vendor_fields.py` — migration helper
- `review_unknowns.py` — **currently stale** (imports `data_loader`, `workblock_segmenter` which are not in this folder). Treat as a sketch unless you refactor it.

### 10.2 Analysis + tests

There are analysis scripts and tests in the folder:

- `analyze_dataset_distribution.py`
- `analyze_persona_patterns.py`
- `debug_hints.py`
- `test_workblock_assignment.py`
- `test_production_readiness.py`
- `test_final_distribution.py`

These serve as evaluation harnesses for:

- segmentation properties (deep vs fragmented)
- assignment accuracy / distribution sanity
- readiness checks

---

## 11) Configuration + dependencies

### 11.1 Config

- `config/project_repos.yaml` — canonical mapping configuration for inference.

### 11.2 Dependencies

- `requirements.txt`
- `requirements_production.txt`

Some inference features are optional (installed only in “production” requirements):

- embeddings (`sentence-transformers`)
- vector search (`faiss`)
- ML (`scikit-learn`, `xgboost`)
- LLM client (`openai`)

---

## 12) End-to-end flow (authoritative)

### 12.1 Current runnable demo

```text
(dataset_by_system/*.json)
  → EIPipeline.load_dataset()
  → EIPipeline.normalize_events()        [parsers.py]
  → EIPipeline.segment_into_workblocks() [workblock_engine.py]
  → EIPipeline.infer_projects()          [inference_engine.py]
  → web_demo.py API payload shaping + UI
```

### 12.2 Broader architecture including “proposed” track

```text
Raw vendor events
  → schema validation / migration tooling (scripts/, vendor_schemas.py)
  → normalization + hint extraction (parsers.py)
  → WorkBlock reconstruction (workblock_engine.py)
  → inference (choose one):
       - current: inference_engine.py (rule/fuzzy + optional small ML)
       - proposed: production_inference_engine.py (cache→embeddings→ML→LLM→fusion)
  → coverage + economics + executive analytics (web_demo.py)
  → human-in-loop review + alias learning (HUMAN_IN_LOOP_COMPLETE.md, alias_learner.py)
  → feedback into config + priors + training data
```

---

## 13) Where to modify things (practical)

### Add a new system integration

- Add a parser in `parsers.py` (or use `GenericParser` if truly generic)
- Ensure `SystemType` has the enum value (in `models.py`)
- Ensure the dataset loader includes the `<system>_events.json` file in `EIPipeline.load_dataset()` systems list

**How to do it without breaking downstream inference:**

1. Make sure `raw_event['system']` matches the key in `ParserFactory._parsers` (e.g. `"github"`, not `"GitHub"`).
2. In your parser, put any “entity identifiers” into `metadata` (repo name, channel, meeting title, doc title, customer name).
3. In `ParserFactory.parse_event()`, add hint extraction for your system and store them into `activity_event.metadata['extracted_hints']`.
4. Smoke test by running the pipeline and verifying:
   - `EIPipeline.normalize_events()` prints your system in the breakdown.
   - `InferenceEngine._extract_metadata_hints()` actually returns non-empty hints.

### Change segmentation “physics”

- `workblock_engine.py`
  - `session_gap_minutes`, `deep_work_threshold_minutes`
  - block splitting logic
  - deep vs fragmented heuristics

**How to tune responsibly:**

- If you increase `min_block_minutes`, you will drop more blocks and reduce “observed time” (coverage decreases).
- If you decrease `session_gap_minutes`, you will create more blocks and increase context switches (fragmentation increases).
- If you change deep-work thresholds, also validate the “meeting load” metric; it’s sensitive to `primary_activity` distribution.

### Improve project mapping quickly

- Add/extend `config/project_repos.yaml`:
  - project aliases
  - repo names
  - keywords

**How to validate quickly:**

- Add a new alias, rerun `/api/run-pipeline`, then inspect a low-confidence WorkBlock’s `reasoning` in the persona payload.
- You should see a `Pattern match (...)` line that references your new alias.

### Improve inference logic

- current path: `inference_engine.py`
- future path: wire in `production_inference_engine.py`

**How to add a new signal (safe pattern):**

1. Compute a feature from the `WorkBlock` (or from event metadata).
2. Append an explainability string to `signals`.
3. Add a contribution `(score, weight)` where:
   - `score` is in `[0, 1]` (unless you deliberately use larger values and rely on capping)
   - `weight` encodes how “trustworthy” the signal is relative to others
4. Keep the “review threshold” semantics (`confidence < 0.5`) consistent.

### Change UI payload / visualizations

- backend: `web_demo.py`
- frontend: `templates/index.html` + `static/*`

**How to avoid getting lost:** add new computed fields in the backend first and return them in JSON; only then wire the frontend visualization.

---

## 14) Debugging playbook (how to troubleshoot quickly)

### 14.1 “Nothing shows up” / empty UI

Check the four pipeline checkpoints:

1. `raw_events` non-empty after `load_dataset()`
2. `activity_events` non-empty after `normalize_events()`
3. `workblocks` non-empty after `segment_into_workblocks()`
4. `workblocks[*].project_id/confidence` populated after `infer_projects()`

### 14.2 “Inference is always unknown”

Most commonly: `extracted_hints` are missing.

- Confirm your parser is storing identifiers into `metadata`.
- Confirm `ParserFactory.parse_event()` is adding `metadata['extracted_hints']`.
- Confirm `InferenceEngine._extract_metadata_hints()` is seeing them.

### 14.3 “Coverage is weird”

Coverage is a product of two things:

- segmentation dropping short blocks (`min_block_minutes`)
- unobserved gap generation (`_build_unobserved_blocks`, day window 08:00-20:00)

If you widen the day window without adding more observed events, coverage will drop.

### 14.4 “Temporal context boost seems wrong”

Ensure workblocks are iterated in chronological order when applying inference. If you refactor pipeline behavior, consider sorting by `start_time` before calling `apply_inference_to_workblocks()`.

---

## 15) Known gaps / reality notes

- `scripts/review_unknowns.py` references missing modules (`data_loader`, `workblock_segmenter`). It’s a stub.
- `production_inference_engine.py` is not the default inference engine used by `EIPipeline`.
- Web demo includes important computations (coverage, timeline shaping, financial rollups) that are not centralized in `EIPipeline`.

---

## 16) Suggested “read order” for deep understanding

1. `README_QUICKSTART.md` / `README.md`
2. `web_demo.py` (what the demo *actually* returns)
3. `ei_pipeline.py` (stage orchestration)
4. `models.py` (what objects look like)
5. `parsers.py` (normalization + hint extraction)
6. `workblock_engine.py` (reconstruction + day analysis)
7. `inference_engine.py` (current matching logic)
8. `production_inference_engine.py` (proposed production direction)
9. `HUMAN_IN_LOOP_COMPLETE.md` + `alias_learner.py` (closed-loop improvement)

