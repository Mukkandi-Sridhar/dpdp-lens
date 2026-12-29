# Architecture: how DPDP-Lens works

> **Project:** DPDP-Lens: Evidence-Verified LLM Auditing of Privacy Policies under India's DPDP Act, 2023

This document explains the code, file by file, so anyone can understand, check or extend it.

## 1. The pipeline

```
                    ┌────────────────────────────────────────────┐
 policy URL / file ─►  fetch.py      download + save snapshot     │
                    │  render.py     headless Chrome if needed    │  "load_policy" in audit.py
                    └──────────────────────┬─────────────────────┘
                                           ▼
                    segment.py    paragraphs with heading path
                                           ▼
                    scope.py      jurisdiction label per paragraph
                                           ▼
            ┌──────────── for each checklist requirement (checklist.py) ────────────┐
            │  retrieve.py   BM25 + embeddings ─► RRF ─► top 6 paragraphs          │
            │  judge.py      GPT-4o-mini: verdict + verbatim quotes (JSON)          │
            │  verify.py     quote, topic and scope checks (deterministic)          │
            │  audit.py      optional multi-run vote                                │
            └───────────────────────────────────────────────────────────────────────┘
                                           ▼
                    audit.py      rule items T1 (date) and S1 (foreign-only rights)
                                           ▼
                    report.py     JSON + Markdown + HTML report card
```

`llm.py` sits under retrieve.py and judge.py. It caches every model call, throttles to the rate limit and retries.

## 2. Files

| File | Job |
|---|---|
| `src/dpdp_lens/checklists/dpdp.yaml` | The 23 requirements (data, not code) |
| `checklist.py` | Loads and validates the YAML (pydantic) |
| `fetch.py` | Downloads a page or reads a local file; saves a snapshot |
| `render.py` | Runs JavaScript pages in headless Chrome |
| `segment.py` | HTML or text → paragraphs with their section headings |
| `scope.py` | Decides which jurisdiction each paragraph applies to |
| `dates.py` | Finds the policy's last-updated date |
| `retrieve.py` | Finds the paragraphs relevant to one requirement |
| `llm.py` | OpenAI calls: cache, throttle, retries |
| `judge.py` | The prompt that asks the model for a verdict with quotes |
| `verify.py` | Quote check and scope check |
| `audit.py` | Runs everything; rule items; voting; result objects |
| `report.py` | Report card as Markdown and HTML |
| `baselines.py` | Keyword baseline (B0) and plain-LLM baseline (B1) |
| `cli.py` | The `dpdp-lens` command |

## 3. Each step in detail

### 3.1 Fetch and snapshot (`fetch.py`, `render.py`)
- Accepts an `http(s)` URL or a local `.html`, `.txt` or `.pdf` file. PDFs need real text; scans are refused.
- Saves the exact bytes as `data/snapshots/<sha256>.html` plus a `.json` sidecar: source, final URL, HTTP
  status, time, SHA-256 and whether the page was rendered. The SHA-256 goes into every result, so anyone can
  prove which version of the policy was audited.
- **JavaScript pages:** `load_policy(render="auto")` first fetches the page normally. If it yields fewer than
  8 paragraphs or 3,000 characters, it opens the page in headless Chrome (`--dump-dom`, about 8 seconds for
  scripts to run) and keeps whichever version has more text. Swiggy is one such page.
  Options: `--render auto | always | never`.

### 3.2 Segmentation (`segment.py`)
- Removes `script`, `style`, `nav`, `header`, `footer`, `form`, `button`, `iframe` and similar.
- Uses the largest of `<main>`, `<article>` or `<body>` as the content.
- Walks the page in order. `h1`–`h6` update a **heading stack**. A short paragraph that is entirely bold
  (e.g. `<p><strong>Sharing</strong></p>`) is also treated as a heading.
- Each text block becomes a paragraph that remembers its path, e.g.
  `["Privacy Policy", "Your Rights", "Residents of the European Economic Area"]`.
- Skips blocks that are mostly links (more than 60% of their text), which removes menus that are not in `<nav>`.
- Merges small neighbours under the same heading (up to 700 characters) and splits long blocks (over 1,500
  characters) at sentence ends. Exact duplicates are dropped.
- Paragraph ids are `P001`, `P002`, … in document order.

### 3.3 Jurisdiction tagging (`scope.py`)
Labels: `global`, `india`, `eu_uk`, `us_state`, `other`. The last three are **foreign-only**.
1. The **nearest heading** that names a jurisdiction decides first (e.g. a heading with "European Economic Area"
   gives `eu_uk`).
2. Otherwise the paragraph's **own text** decides, but only with a restricting phrase such as "If you are a
   resident of the EEA", "for users located in California" or "If you are a California resident". A plain
   mention ("inspired by laws such as the GDPR") does not restrict.
3. Matching is case-sensitive, so the words "us", "eu" and "uk" inside normal English never trigger a label.

### 3.4 Retrieval (`retrieve.py`)
- **BM25** (keyword search) over "section heading + paragraph text", with the query = requirement title + its
  `queries` list from the YAML.
- **Embeddings** (`text-embedding-3-small`, cosine similarity) with the query = title + question. This catches
  different wording, e.g. "remove your account" for erasure. `--no-embeddings` turns it off.
- The two rankings are combined with **Reciprocal Rank Fusion** (k = 60). The top **6** paragraphs (`--k`) are
  given to the model in document order.

### 3.5 Judgement (`judge.py`)
The model gets one requirement (question + criteria from the YAML) and the 6 excerpts, each labelled with id,
section and jurisdiction. Main rules in the prompt:
- use only the excerpts;
- for `present` or `partial`, copy the exact words as evidence, at most 300 characters each, with the excerpt id;
- rights text in a foreign-only section does not cover Indian users;
- vague promises are at most `partial`.

Output (JSON): `verdict`, `evidence[{paragraph_id, quote}]`, `applies_to`, `rationale`, `confidence`.

### 3.6 Deterministic checks (`verify.py`)
**Quote check.** Text is normalised (Unicode NFKC, curly quotes and dashes made plain, lower case, punctuation
removed, spaces collapsed). A quote is:
- `exact` if it is a substring of some paragraph (the cited paragraph is searched first, but any paragraph counts);
- `fuzzy` if it is 25+ characters, has a RapidFuzz partial-ratio ≥ 95 with a paragraph (small typos), **and** has the
  same numbers and negative words as the matching text;
- `not_found` otherwise.

A `present` / `partial` verdict with **no** valid quote becomes `unclear` (flag `unverified_evidence`).

**Topic check.** The quote must contain a word that belongs to the requirement (`proof_words` in the YAML). If no valid
quote does, the verdict becomes `unclear` (flag `off_topic_evidence`). Open questions such as N1, N2 and D4 have no word
list, because any wording can answer them.

**Scope check.** For a rights item (`india_right: true` in the YAML), if **every** valid quote is in a
foreign-only paragraph, the verdict becomes `absent` (flag `foreign_scope_only`).

Each check can be switched off (`--no-quote-check`, `--no-topic-check`, `--no-scope-check`) to measure how much they help.

### 3.7 Voting (`audit.py`)
With `--runs 3`, each requirement is judged three times: run 1 at temperature 0, runs 2–3 at 0.7. Each answer is
checked, and the final verdict is the one that at least 2 of 3 agree on; otherwise `unclear`. Disagreement adds
the flag `unstable`, and `agreement` records the share that agreed.

### 3.8 Rule items (`audit.py`, `dates.py`)
- **T1 (updated after the Act):** `dates.py` looks for cues ("Last updated", "Effective", "Updated", "Revised
  on", …) in the text **and headings**, reads the first date within 60 characters (Indian DD/MM/YYYY, "12th March,
  2024", "March 12, 2024", ISO, "Nov 2025") and takes the most recent. On or after 11 Aug 2023 → `present`,
  before → `absent`, no date → `unclear`.
- **S1 (rights cover Indian users):** if any rights item was marked `foreign_scope_only` → `absent`; if rights
  were found and none are foreign-only → `present`; if no rights text was found → `unclear`.

### 3.9 Score and report (`audit.py`, `report.py`)
- **Readiness score** = (present + ½ × partial) ÷ statutory items that are not `not_applicable`.
  Derived items (C3, S1, T1, T2) are reported but not counted in the score.
- Outputs: `<name>.json` (everything), `<name>.md` and `<name>.html` (report card with quotes and flags).

## 4. The model layer (`llm.py`)
- **Cache:** every call is stored in `data/cache.sqlite` under a SHA-256 of (model, prompt, settings, run
  number). Re-running costs nothing and returns identical answers, which makes results reproducible.
- **Provider:** uses OpenRouter if `OPENROUTER_API_KEY` is set, otherwise OpenAI.
- **Budget:** the price of every request is saved, and the program stops before the total passes
  `DPDP_LENS_BUDGET_USD` (default $2). A model without a known price in `PRICES` is refused.
- **Throttle:** stays under a tokens-per-minute limit (`DPDP_LENS_TPM`, default 28,000).
- **Retries:** up to 6 attempts with growing waits (2 s doubling to 60 s) on rate-limit, timeout, connection and
  server errors.
- JSON mode is used for every chat call; a reply that is not JSON is kept as `_parse_error` and becomes `unclear`.
- Model defaults: `gpt-4o-mini` for judging and `text-embedding-3-small` for search. Set them with `--model` or
  `DPDP_LENS_MODEL` / `DPDP_LENS_EMBED_MODEL`.

## 5. Result record (JSON)

| Field | Meaning |
|---|---|
| `source`, `final_url`, `rendered` | What was audited and how it was loaded |
| `sha256`, `fetched_at` | Fingerprint and time of the exact page read |
| `audited_at`, `tool_version`, `checklist_version` | When, and with which versions |
| `model`, `prompt_sha`, `config` | Which model, which prompt (hash), which settings |
| `policy_date`, `policy_date_evidence` | Date found and the text it came from |
| `n_paragraphs`, `n_chars`, `scope_counts` | Size of the policy and how many paragraphs per jurisdiction |
| `items[]` | One entry per requirement (below) |
| `llm_stats` | Calls, cache hits, tokens used |

Each item: `id`, `title`, `category`, `kind`, final `verdict`, `model_verdicts` (raw), `checked_verdicts`
(after checks), `agreement`, `evidence[]` (quote, where found, `exact`/`fuzzy`/`not_found`, score, jurisdiction),
`flags`, `rationale`, `confidence`, `applies_to`, `excerpt_ids` (what the model saw), `legal_basis`.

**Flags:** `unverified_evidence`, `off_topic_evidence`, `some_quotes_not_found`, `foreign_scope_only`, `model_says_foreign_only`
(the model thought so; recorded only, the verdict is not changed), `unstable`.

## 6. Commands

```bash
dpdp-lens audit <url-or-file> [--name N] [--out data/reports]
dpdp-lens batch apps.csv --out data/runs/<run-name>     # CSV: app_id,name,sector,url; resumable
dpdp-lens quick <url-or-file>                           # words only, no AI and no key
dpdp-lens web [--port 8010]                             # demo page, only on this computer
dpdp-lens checklist [--unverified]
```
Options: `--runs`, `--k`, `--model`, `--no-embeddings`, `--no-quote-check`, `--no-topic-check`, `--no-scope-check`,
`--render`, `--cache`, `--snapshots`.

`batch` writes one JSON line per app to `results.jsonl` and an HTML card per app. Failed apps are recorded with
their error and the run continues. Running it again skips apps already done.

## 7. Tests

`tests/` uses a **fictional** policy (`src/dpdp_lens/examples/example_policy.html`, "Example Bites") and a fake model,
so no key or internet is needed. They cover segmentation, headings, menus, jurisdiction tagging, Indian date
formats, quote checking (exact, fuzzy, invented, wrongly cited, changed number, added "not"), the topic and scope checks,
the spending limit, the web page, difficult inputs (encodings, PDFs, broken websites), the label checker, the simple version, voting, the BM25-only mode,
rule items, the keyword baseline and the report outputs.

```bash
.venv/bin/pytest
```

## 8. How to extend

| To… | Change |
|---|---|
| add or edit a requirement | the YAML only (`id`, `question`, criteria, `legal_basis`, `queries`, `india_right`) |
| add a jurisdiction | `_MARKERS` in `scope.py` |
| use another model | `--model` (any OpenAI chat model with JSON mode) |
| add a baseline | a function in `baselines.py` returning `{requirement_id: verdict}` |
| refuse or accept other kinds of text | `check_text` in `intake.py` |
