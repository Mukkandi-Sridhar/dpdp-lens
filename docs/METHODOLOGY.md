# Methodology

> **Project:** DPDP-Lens: Evidence-Verified LLM Auditing of Privacy Policies under India's DPDP Act, 2023

## Research questions

| | Question |
|---|---|
| **RQ1** | How ready are popular Indian apps' privacy notices for the DPDP Act's notice and rights duties, overall, per requirement and per sector? |
| **RQ2** | Does an LLM auditor whose verdicts must carry **verified verbatim evidence** agree better with careful human review than (a) keyword rules and (b) a plain LLM reading the whole policy? In particular, does it reduce **false compliance** (saying a duty is met when it is not)? |
| **RQ3** | How often do Indian apps offer data rights **only to foreign residents** (copied GDPR/CCPA sections) and not to Indian users? |
| **RQ4** | How many notices are available in, or point to, an Indian language (Act s.5(3))? |

## Closest prior work

APLiance (arXiv:2604.10832, Apr 2026) checks privacy policies against DPDP Act Sections 1–7 with an LLM and
access-control rules, on 25 policies. DPDP-Lens differs in verified verbatim evidence, coverage beyond Section 7
and of the Rules, 2025, the foreign-only rights check, and scale. The paper must cite it and compare against it
(B3).

## Systems compared

| ID | System |
|---|---|
| B0 | Keyword rules (`baselines.keyword_baseline`) |
| B1 | Plain LLM: whole policy, all requirements in one prompt, no evidence (`baselines.plain_llm_baseline`) |
| B2 | DPDP-Lens pipeline without checks (`--no-quote-check --no-topic-check --no-scope-check`) |
| B3 | APLiance-style baseline: LLM fills fixed attributes with a justification, rules decide (after Dhakar, Sural and Sinha, arXiv:2604.10832); compared on the requirements both cover |
| **DPDP-Lens** | Full pipeline |

Ablations: BM25 only (`--no-embeddings`), no quote check, no topic check, no scope check, `--runs 3` vote, `gpt-4o` vs `gpt-4o-mini`.

## Dataset

- **Sampling frame:** popular apps on Google Play (India), 10 sectors (payments/banking, lending, health,
  education, e-commerce, food, mobility, government, social/media, gaming), about 15 apps per sector.
- **Collection:** the privacy-policy link from each app's store listing. Each page is saved with its SHA-256,
  fetch time and whether it was rendered with headless Chrome. Failures are recorded, not dropped silently.
- **Ethics:** public pages only, no personal data, polite request rate. Results are reported per sector;
  per-app report cards are a research artefact, not an accusation, and are labelled as a text-only readiness check.

- **Status (11 Dec 2026):** 149 apps listed, 121 policies collected, 115 distinct. The sample is purposive (popular
  apps chosen by hand), so percentages describe this sample, not all Indian apps. A first rule scan found only 1 policy
  with foreign-only named rights, so RQ3 is likely a minor result.

## Which policies are used for what

| Set | Policies | Use |
|---|---|---|
| dev | 10, one per sector | Finding and fixing problems. Results on these are **not** reported as performance |
| pilot | 5 | Improving the labelling guide |
| main | 40 | The final test. Labelled by hand before anyone reads the tool's answers for them |
| all | 115 | The readiness survey |

The sets dev, pilot and main do not overlap (`scripts/run_audit.py`). The method was frozen on 23 Dec 2026 before the full
run; the SHA-256 of the checklist and of the judging, checking, search and audit code is in `data/frozen_method.txt`.
The model is `gpt-4o-mini` (chosen for cost), at temperature 0.

## Human reference labels

- A written guideline per requirement (from the checklist's `present_if` / `partial_if` text, with examples).
- A pilot on 5 policies to fix the guideline, then the main set.
- Labels are given **blind**: the annotator never sees the tool's output before labelling.
- Each label records the verdict and the supporting sentence(s).
- If only one annotator is available, a second pass on a random 20% after two weeks measures
  intra-annotator consistency; a legal reviewer checks a sample of labels and the checklist itself.
  The paper must state how many annotators there were.

## Metrics

| Metric | Definition |
|---|---|
| **False compliance rate** (primary) | Share of human-`absent` items the system calls `present` or `partial` |
| Accuracy, macro-F1 | Over the five verdicts and over the binary met / not-met view |
| Cohen's kappa | System vs human |
| Evidence validity | Share of quotes that occur in the policy (automatic) and that support the verdict (human sample) |
| Stability | Agreement across `--runs 3`; Fleiss' kappa across runs |
| Cost, time | Tokens and seconds per policy |

Statistics: 95% bootstrap confidence intervals over policies; McNemar's test for paired comparisons between
systems on the same items.

## Reproducibility

Every result stores the tool version, checklist version, model, a hash of the judging prompt, the run
configuration and the SHA-256 of the exact page read. Model calls are cached in `data/cache.sqlite`, so
re-running a configuration reproduces it exactly.

## Limits

- Text only: a policy can promise what an app does not do, and the reverse.
- The verdict depends on retrieval. If the right paragraph is not among the top-k excerpts, the model may
  answer `absent` wrongly. Report retrieval recall on the labelled set.
- Most Rules duties apply from May 2027. Findings describe readiness, not violations.
- The checklist reflects one reading of the Act and Rules and must be reviewed by a lawyer.
