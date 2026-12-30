# DPDP-Lens: open-source DPDP Act privacy policy checker

**Evidence-verified LLM auditing of privacy policies under India's Digital Personal Data Protection (DPDP) Act, 2023**

[![tests](https://github.com/Mukkandi-Sridhar/dpdp-lens/actions/workflows/tests.yml/badge.svg)](https://github.com/Mukkandi-Sridhar/dpdp-lens/actions/workflows/tests.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg)

DPDP-Lens is a Python tool that checks the privacy policy of an app or website against 23 requirements based on India's
**DPDP Act, 2023** and the **DPDP Rules, 2025**: notice, consent withdrawal, user rights, grievance redressal, data breach,
retention, security and children's data. A large language model (LLM) gives each verdict and must quote the policy. Ordinary
code then checks the quote, and a claim without valid evidence is not accepted.

[Quick start](#quick-start) · [Web page](#web-page) · [Simple version](simple_version/README.md) · [How it works](#how-it-works) · [Checklist](docs/CHECKLIST.md) · [Results](docs/RESULTS.md) · [FAQ](#faq)

## Try it in two minutes, without a key

```bash
git clone https://github.com/Mukkandi-Sridhar/dpdp-lens.git && cd dpdp-lens
python3 -m venv .venv && .venv/bin/pip install -e .
.venv/bin/dpdp-lens web        # then open http://127.0.0.1:8010 and choose "Test a quote"
```

![A quote that says 7 days is rejected, because the policy says 30 days](docs/images/test-a-quote.png)

The policy says 30 days. A quote that says 7 days is rejected by code, not by another AI.

## Why DPDP-Lens

- **Evidence for every claim:** each `present` or `partial` verdict carries the exact sentence from the policy.
- **Checks written in code, not another prompt:** a model's quote is matched against the saved page.
- **Hybrid search (RAG):** BM25 keyword search and embeddings, joined with Reciprocal Rank Fusion.
- **Reproducible:** page snapshots with SHA-256, saved model answers, and the prompt hash in every record.
- **Low cost:** auditing 115 policies cost about $0.60 with `gpt-4o-mini`, and a spending limit is built in.
- **Editable legal checklist:** one YAML file, with the section of the Act or Rules for each statutory item.

For privacy researchers, developers, students and compliance teams who want a first readiness check.

## Three checks on every quote

| Check | What it rejects |
|---|---|
| **Quote check** | Text that is not in the policy. Numbers and negative words ("not", "never") must match exactly |
| **Topic check** | A real sentence about a different subject |
| **Scope check** | A right offered only to foreign residents, such as copied GDPR or CCPA text |

> **Not legal advice.** DPDP-Lens checks what a policy *says*, not what a company *does*. Most of the duties apply from about
> 13 May 2027, so an audit today measures *readiness*, not violations. The legal references were compared with the Gazette
> text by the author, not by a lawyer (see [docs/law/review.md](docs/law/review.md)).

## Status

Research prototype. **Accuracy has not been measured yet**: it needs policies labelled by a person, which is the next step.

First audit: 115 popular Indian apps, `gpt-4o-mini`, 2,415 verdicts.

| Requirement | Policies the tool marked `present` or `partial` (of 115) |
|---|---|
| Security safeguards | 109 |
| Right to erase data | 85 |
| Breach notification to users | 13 |
| Notice in an Indian language | 9 |
| Right to nominate | 8 |
| Complaint to the Data Protection Board | 4 |

The checks rejected 131 of the model's 1,373 "covered" claims (9.5%): 99 off topic, 27 not found word for word and 5 for
foreign residents only. Few quotes were invented: 16 of the 27 were real sentences joined together. These are unverified
tool outputs, and some are known to be wrong. All results and limits are in [docs/RESULTS.md](docs/RESULTS.md).

## How it works

```
policy URL ─► fetch + snapshot (SHA-256) ─► headless render if needed
          ─► split into paragraphs that keep their heading path
          ─► tag each paragraph's jurisdiction (global / india / eu_uk / us_state / other)
          ─► per requirement: BM25 + embedding search, fused with Reciprocal Rank Fusion
          ─► LLM verdict with verbatim quotes (JSON)
          ─► quote check ─► topic check ─► scope check ─► optional multi-run vote
          ─► report card (JSON, Markdown, HTML)
```

Two items are computed by rules, not the model: **T1** (policy dated on or after 11 Aug 2023) and **S1** (rights
offered to Indian users and not only to foreign residents). Every model call is cached, so re-running an audit
is free and gives the same result.

## Example output

```
| ✅ | N1 | Personal data collected is described | present | "We collect your name, mobile number, …" |
| ❌ | R3 | Right to erase data | absent `foreign_scope_only` | "If you are a resident of the EEA, …" |
| ❔ | N5 | Complaint to the Data Protection Board | unclear `unverified_evidence` | quote not found in policy |
| ❌ | T1 | Updated after the Act was passed | absent | "Last updated: 5th January, 2022" |
```

Each audit also writes a JSON record (verdicts, quotes and where they were found, model, prompt hash, checklist
version and a SHA-256 of the exact page that was read) and a self-contained HTML report card.

## Quick start

For AI audits you need an API key and Python 3.11 or newer.

```bash
git clone https://github.com/Mukkandi-Sridhar/dpdp-lens.git && cd dpdp-lens
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"   # [dev] adds the tests and label tools
cp .env.example .env   # add your OPENROUTER_API_KEY or OPENAI_API_KEY
```

Pages built with JavaScript are rendered with a local Chrome/Chromium when needed (`--render auto`).

## Web page

```bash
.venv/bin/dpdp-lens web        # then open http://127.0.0.1:8010
```

- **Check with AI:** paste a link or a text and get the report card. This needs an API key.
- **Quick check without AI:** shows the sentences that contain the words of each requirement. No key; it gives no verdicts.
- **Test a quote:** write any quote and see why the code accepts or rejects it. No key and no AI.
- **Saved reports:** report cards of an earlier run on your computer.

The page runs only on your own computer. To understand the idea first, read the
[simple version](simple_version/README.md): one small Python file that needs no installation.

## Command line

```bash
# look for the words of each requirement, without AI or a key
.venv/bin/dpdp-lens quick https://example.com/privacy-policy

# one policy with AI (URL or local .html/.txt/.pdf)
.venv/bin/dpdp-lens audit https://example.com/privacy-policy --name example

# many apps: CSV with columns app_id,name,sector,url  (resumable)
.venv/bin/dpdp-lens batch data/apps.csv --out data/runs/v0.1

# audit a fixed set of the saved policies: dev (10), main (40) or all (115)
.venv/bin/python scripts/run_audit.py --set dev --out data/runs/dev
.venv/bin/python scripts/summarise_run.py data/runs/dev/results.jsonl

# the checklist, and the legal references still to verify
.venv/bin/dpdp-lens checklist
.venv/bin/dpdp-lens checklist --unverified
```

Options for experiments: `--runs 3` (ask three times and vote; disagreement gives `unclear`), `--k` (excerpts
per requirement), `--no-embeddings` (BM25 only), `--no-quote-check`, `--no-topic-check`, `--no-scope-check` (ablations),
`--model gpt-4o`. The default model is `gpt-4o-mini`, and the program stops before its total
spending passes `DPDP_LENS_BUDGET_USD` (default $2).

## Demo and tests without an API key

```bash
.venv/bin/python scripts/demo.py               # every step on one real policy (sample AI answers, marked as samples)
.venv/bin/python scripts/test_proof_check.py   # are true quotes accepted and false quotes rejected?
.venv/bin/python scripts/test_search.py        # does the search find the right paragraph?
```

To measure accuracy after labelling, and to compare with simpler methods:

```bash
.venv/bin/python scripts/check_labels.py data/labels/pilot   # finds blanks and copying mistakes in the sheets
.venv/bin/python scripts/run_baselines.py B0                 # keyword rules (B1 = plain AI, needs a key)
.venv/bin/python scripts/run_audit.py --set main --no-checks --out data/runs/B2_no_checks
.venv/bin/python scripts/final_results.py                    # runs only when all 40 test sheets are complete
```

These scripts and `run_audit.py` read saved policies, which are not in the repository. First run `scripts/collect_policies.py`,
then `scripts/scan_corpus.py`. Policies may have changed since our copy, so your numbers can differ.

## The DPDP checklist

[`src/dpdp_lens/checklists/dpdp.yaml`](src/dpdp_lens/checklists/dpdp.yaml) has 23 items in seven groups:
notice (N1–N6), rights (R1–R5), grievance (G1–G2), data handling (D1–D4), children (C1–C3), scope (S1) and
currency (T1–T2). Each statutory item names its section of the Act or rule of the Rules. Edit the YAML to change
the checklist; no code change is needed.

## Research use

DPDP-Lens was built for a measurement study of the readiness of popular Indian apps' privacy notices. See
[docs/METHODOLOGY.md](docs/METHODOLOGY.md) for the research questions, baselines, metrics and annotation protocol.

## Tests

```bash
.venv/bin/pytest
```

The tests use a fictional policy and a fake model, so they need no API key.

## Documentation

| Read this | To learn |
|---|---|
| [docs/PROJECT_OVERVIEW.md](docs/PROJECT_OVERVIEW.md) | **Start here.** What the project is, why it matters, what is new, in simple words |
| [docs/CHECKLIST.md](docs/CHECKLIST.md) | All 23 requirements in plain words, with the law sections |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | How the code works, step by step and file by file |
| [docs/METHODOLOGY.md](docs/METHODOLOGY.md) | The research method: questions, data, baselines, metrics, statistics |
| [docs/ROADMAP.md](docs/ROADMAP.md) | What is done, what is next, and the risks |
| [docs/PROGRESS_LOG.md](docs/PROGRESS_LOG.md) | Dated record of what was done and found |
| [docs/RESULTS.md](docs/RESULTS.md) | Every result measured so far, with its limits |
| [docs/LEGAL_LANDSCAPE.md](docs/LEGAL_LANDSCAPE.md) | DPDP vs GDPR, CCPA and PIPL; rights India lacks; existing tools |
| [docs/GLOSSARY.md](docs/GLOSSARY.md) | Meaning of every legal, project and AI term |
| [docs/law/README.md](docs/law/README.md) | Getting the official Act and Rules and verifying the checklist |

## FAQ

**What is the DPDP Act?** The Digital Personal Data Protection Act, 2023 is India's law on personal data. The DPDP Rules,
2025 add the details. Most duties for companies apply from about 13 May 2027.

**Does it tell me if my company is DPDP compliant?** No. It shows which duties a policy mentions and the text that supports
each answer. Compliance also depends on what the company does, and needs a lawyer.

**How is it different from asking a chatbot?** A chatbot can misquote a policy, or quote a sentence that proves something
else. DPDP-Lens looks for each quote in the saved policy and rejects the claim if it fails a check.

**How accurate is it?** Not measured yet. Human labelling is the next step, and the result will be published here.

**Does it check GDPR or CCPA?** No. It only recognises rights written for foreign residents, so that they are not counted for
users in India.

**Which policies can it read?** English policies as web pages, PDFs with real text, text files or pasted text. It refuses scanned
PDFs, other languages and pages with too little text, and says why.

**Which models can I use?** `gpt-4o-mini` (default) or `gpt-4o`, with an OpenRouter or OpenAI key. For another OpenAI chat
model, add its price to `PRICES` in `llm.py`.

**Where does the policy text go?** The excerpts are sent to the API provider you choose. Use it on public policies.

## Data

`data/` holds the app list, policy URLs, SHA-256 fingerprints and summary results. The copied policy texts and the answers for
each app are **not** published. Policies change, so a page collected today may differ from the one audited in December 2026.

## Related work

The closest work is APLiance (Dhakar, Sural and Sinha, [arXiv:2604.10832](https://arxiv.org/abs/2604.10832)), which checks
privacy policies against Sections 1 to 7 of the DPDP Act. See [docs/METHODOLOGY.md](docs/METHODOLOGY.md).

## Contributing and citing

See [CONTRIBUTING.md](CONTRIBUTING.md). Corrections to the legal checklist are especially welcome. To cite the project, use
[CITATION.cff](CITATION.cff). Changes are listed in [CHANGELOG.md](CHANGELOG.md). For security problems, see
[SECURITY.md](SECURITY.md).

## Licence

Apache-2.0. See [LICENSE](LICENSE).
