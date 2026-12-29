# Progress log

> **Project:** DPDP-Lens: Evidence-Verified LLM Auditing of Privacy Policies under India's DPDP Act, 2023

A dated record of what was done, what was found and what was decided. Newest first. Every number here comes
from an actual run. Nothing is estimated or invented.


## 2026-12-11: Dataset, law check, rule scan, labelling kit (roadmap weeks 1 and 2)

### Done
- **App list:** `data/apps.csv`, 149 apps in 10 sectors. Name, installs and policy link are read from each app's
  Google Play (India) listing by `scripts/build_app_list.py`. Candidate ids were chosen by hand, so this is a
  purposive sample of popular apps, not a random one.
- **Collection:** 121 of 149 policies collected and fingerprinted; 28 failures recorded with reasons in
  `data/corpus.csv` (sites that refuse access, dead links, pages that stay empty). After removing pages shared by
  several apps, **115 distinct policies**. The target was 140; it was missed.
- **Law check:** all 19 Act references checked against the Gazette text ([law/review.md](law/review.md)). The 9
  Rules references are still open. Important point found: s.5(1)(ii) requires the notice to explain only consent
  withdrawal and grievance rights, so R1-R4 need a legal reviewer's view.
- **Rule scan (no AI):** `scripts/scan_corpus.py`; totals in `data/scan_summary.json`.
- **Labelling kit:** [ANNOTATION_GUIDE.md](ANNOTATION_GUIDE.md), 5 pilot and 40 main sheets
  (`scripts/make_label_sheets.py`, fixed seed), no tool output shown.
- **Evaluation code:** `src/dpdp_lens/evaluate.py` and `scripts/evaluate.py` (accuracy, false compliance rate, kappa,
  macro-F1, bootstrap intervals, McNemar), tested on hand-computed cases.
- **Tests:** 39, all passing.

### Findings from the scan (115 distinct policies)
These count what the text **mentions**. They are not compliance verdicts.

| Check | Policies |
|---|---|
| Names the DPDP Act | 12 (10%) |
| Names only the older IT Act / SPDI Rules | 40 (35%) |
| Mentions India's Data Protection Board | 5 (4%) |
| Mentions the right to nominate | 6 (5%) |
| Promises to tell users about a data breach | 10 (9%) |
| Mentions withdrawing consent | 75 (65%) |
| Names a grievance or nodal officer | 58 (50%) |
| Sets the child age at 13 or 16 (the Act says 18) | 14 (12%) |
| Dated before the Act / no date found | 10 / 57 |

- **Keyword matching is not enough:** baseline B0 marks N5 (complaint to the Board) as met in 78 policies; only 5
  name the Board. For R4 (nominate) it is 15 against 6.
- **Foreign-only rights (RQ3): the idea is not supported so far.** 28 policies have foreign-only sections, but only
  1 (edX) offers named data rights only to foreign residents. Do not present this as a main finding.

### Errors found by reading the matches
- 12 false matches were removed and listed with reasons in `data/scan_review.csv` (e.g. an arbitrator "nominated by the
  Lender", government site footers that print a recent date). The European Data Protection Board was counted as
  India's Board; the rule was fixed.
- The date finder missed dates such as "24-August-2026" and dates outside the main text. Fixed, with tests. Dates rose
  from 50 to 61 policies before review (58 after).

### Not done
- No AI audit has run: there is still no valid OpenAI key. So there are no verdicts, scores or accuracy figures.
- No policy has been labelled. Labels must come from a person.
- The method is not frozen, because the AI pilot has not run.

---

## 2026-12-04 (later): Title decided

**Final title:** DPDP-Lens: Evidence-Verified LLM Auditing of Privacy Policies under India's DPDP Act, 2023

Optional paper-only hook: "No Quote, No Credit: ..." Chosen because "Evidence-Verified" is the clearest
difference from APLiance and is already built and tested.

---

## 2026-12-04 (later): Correction on novelty

A web check for title ideas found **APLiance** (Dhakar, Sural, Sinha; IIT Kharagpur and Rutgers;
arXiv:2604.10832, 12 Apr 2026). It uses an LLM plus attribute-based access-control rules to check privacy
policies against the DPDP Act. It covers Sections 1–7 only, tested 25 policies, reported 94.5% attribute
accuracy (272 TP, 106 TN, 11 FP, 11 FN over 400 policy-attribute pairs) and found no policy fully compliant.
These figures come from a partly summarised read of the paper and must be checked against the full PDF before
citing.

**The earlier statement "no LLM audit of the DPDP Act was found" was wrong.** Our novelty is now stated as:
verified verbatim evidence, wider coverage (Sections 8, 9, 11–14 and the Rules, 2025), the foreign-only rights
check, a larger sector-level study, and a head-to-head comparison including an APLiance-style baseline. See
[PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) section 3.

Title ideas checked: "DPDP-Lens", "No Quote, No Credit" and "Show Me the Clause" did not match any existing
paper or tool in web searches on 4 Dec 2026.

---

## 2026-12-04: Project start

### Decisions
- **Direction:** an evidence-grounded audit of Indian apps' privacy policies under the DPDP Act, 2023 and the
  DPDP Rules, 2025.
- **Prior-work check (web search, 4 Dec 2026):** LLM-based audits exist for the US CCPA (PrivAudit) and for
  policy vs Google Play data-safety labels across thousands of apps (PoPETs 2026 "Disclosure Divergence",
  PolicyGapper, PrivPRISM). No LLM audit of Indian apps under the DPDP Act was found in that first search
  (**corrected later the same day: see APLiance above**). Novelty therefore rests on
  India-specific duties, the foreign-only rights finding and deterministic quote verification.
- **Licence:** Apache-2.0. **Owner:** M. Sridhar.
- **Checklist v0.1:** 23 requirements (19 statutory, 4 derived).

### Built
- Full pipeline: fetch and snapshot, headless-Chrome render fallback, segmentation with heading paths,
  jurisdiction tagging, date finder, hybrid retrieval (BM25 + embeddings + RRF), GPT-4o judge with verbatim
  quotes, quote check, scope check, multi-run vote, rule items T1 and S1, report card (JSON, Markdown, HTML).
- Baselines: B0 keyword, B1 plain LLM.
- CLI: `audit`, `batch` (resumable), `checklist --unverified`.
- **32 automated tests, all passing** (fictional policy and fake model; no API calls).

### Pilot on real policies (no AI step)
Fetched 6 public privacy pages and ran everything except the model.

| Policy | How loaded | Paragraphs | Date found | Notes |
|---|---|---|---|---|
| Swiggy | needed Chrome render (plain fetch gave 0 paragraphs) | 44 | 2026-04-17 | |
| Zomato | plain | 78 | 2025-07-25 | |
| Flipkart | plain | 35 | 2026-04-01 | |
| PhonePe | plain | 63 | 2026-05-15 | Date is in a heading; fixed the date finder to read headings |
| DigiLocker | Chrome render | 3 | 2017-03-14 | The URL used is probably not the full policy page; fix in the app list |
| Paytm | Chrome render | 4 | none | The URL used showed a travel page, not the policy; fix in the app list |

No foreign-only sections were detected in these four policies, so the foreign-only finding (RQ3) has not been
seen on real data yet.

The keyword baseline (B0) marked between 11 and 15 of the 21 AI-checked items "present" on these four
policies. B0 is only a baseline; these are **not** compliance results.

### Fixes made from the pilot
1. JavaScript pages: added the headless-Chrome fallback (`render.py`).
2. Dates in headings: the date finder now reads headings too (PhonePe).
3. Menus not inside `<nav>`: skip text blocks that are more than 60% links. PhonePe's top menu still leaks in
   as one paragraph; it is harmless noise and is left for now.
4. Noisy search words: removed "email address" and "contact details" from G2, because they matched
   data-collection paragraphs.

### Blockers
- ⛔ **OpenAI key expired** (API answered 401: "Your API key has expired"). No AI audit has run yet, so there
  are no verdict results. Needs a new key in `.env`.
- ⛔ **Official legal texts:** MeitY and India Code refuse automated downloads (HTTP 403). The Act and Rules
  PDFs must be downloaded in a browser into `docs/law/`. Until then all 28 legal references stay
  `verified: false`.
- Retrieval was checked with BM25 only. Without embeddings some top excerpts were off-topic (e.g. for erasure on
  Swiggy, the top excerpt was a data-transfer paragraph). The hybrid search needs the key to be tested.

### Next
1. New key → audit Zomato, Swiggy, Flipkart, PhonePe → read every report card by hand.
2. Download the legal PDFs → verify the checklist.
3. Build the 150-app list.

## 2026-12-11 (later): DPDP Rules, 2025 checked
- The official Rules PDF (G.S.R. 846(E)) could be downloaded from the MeitY link this time. All 9 Rules references were
  checked and made more exact, so all 28 legal references are verified. Checklist version 0.1.2.
- Findings for the legal reviewer (90 days, retention, rights information) are in [law/review.md](law/review.md).
- Still blocked: the OpenAI key, and labelling by a person.

## 2026-12-23: weeks 3 and 4, the parts that need no API key and no labels
- **Proof check tested** on 115 policies (`scripts/test_proof_check.py`, seed 2026). It had a serious weakness: quotes
  with a changed number were always accepted (155 of 155) and quotes with an added "not" nearly always (861 of 897),
  because they are more than 95% similar. Fix: numbers and negative words must match. After the fix 0 of 155 and 0 of
  897 are accepted; exact copies 2300 of 2300; one missing letter 2277 of 2295; sentences from other policies 8 of 2298
  (they look like shared standard sentences). The test covers only these kinds of change.
- **Topic check added.** A short trial with a small local model (Qwen2 1.5B, 2 policies, 42 answers) showed quotes that
  are real but about something else: 9 of its 20 "covered" claims. A quote must now contain a word of the requirement
  (`proof_words` in the checklist). The trial was stopped and the local model removed; two policies prove nothing about
  accuracy.
- **Search tested** (`scripts/test_search.py`, keyword search only, 243 cases): a right paragraph is in the top 6 in 236
  (97%). It was 234 before language names were added to N6. The cases come from key-word patterns, which favours
  keyword search, and the N6 change was checked on the same policies.
- **Code:** long audit function split into steps, comments on every function, `scripts/demo.py`. 43 tests pass.
- **Model and cost:** default model is now `gpt-4o-mini`, through OpenRouter or OpenAI. The program stops before total
  spending passes $2 (`DPDP_LENS_BUDGET_USD`). `scripts/run_audit.py` runs the dev, main or full set from saved pages.
  46 tests pass.
- **First real AI audit (10 dev policies, one per sector, about $0.05).** 210 answers; the AI said "covered" (present or
  partial) 116 times. Reading every card showed that the topic check was too strict: it rejected 19 answers, and 13 of
  those quotes were good ("We'll respond to your request without undue delay"). Fix (checklist 0.2.1): no word list for
  the open questions N1, N2 and D4, and wider lists for R1, R5, D1, D3 and C1. Same saved answers after the fix: 109 kept,
  6 off-topic, 1 quote not found. The lists were tuned on these 10 policies, so this is not a performance figure.
- **Known errors that pass the checks:** for one government app the AI used a table of usage by language as proof that the
  policy is available in those languages (N6). Only human labels can measure how often this happens.
- **Method frozen**, then the full run on 115 policies was started. Results go to [RESULTS.md](RESULTS.md).
- **Not done:** pilot and main labels, baselines B1 and B2 on the main set, accuracy.
- **Full audit finished:** 115 policies, 2,415 answers, `gpt-4o-mini`, checklist 0.2.1, $0.60 for everything so far. The AI
  said "covered" 1,373 times and the checks rejected 131 (9.5%): 99 off-topic, 27 not found word for word, 5 foreign-only.
- Of the 27 quotes not found word for word, 16 were real sentences that the AI had joined together, 8 were partly real, and 3 had no part in the policy. So few quotes were invented, and our check is strict about joined quotes. The method was **not** changed after seeing this, because it was frozen; joined quotes are a
  limit to report, or a change for a later version before the labels are used.
- **Bug fixed:** the first full run crashed ("deque mutated during iteration") because the speed limiter was not safe for
  several policies at once. `llm.py` now uses a lock, one failed policy no longer loses the others, and a test was added
  (47 pass). The saved answers were reused. The frozen files did not change.
- **Known wrong answer:** for one social media app, T2 was called "partial" from a sentence about the 2011 SPDI Rules, not the DPDP Act.

## 29 December 2026

- **Web page** (`dpdp-lens web`): check a link or a pasted text, test any quote against our checks without AI, and open saved
  report cards. It runs only on the local computer, refuses requests from other websites, and does not list the 45 policies
  kept for labelling.
- **Simple version** (`simple_version/`): the main idea in one small file with sample answers, for explaining the project.
- **Baselines on the 40 test policies:** B0 (keyword rules) and B2 (our pipeline without checks) are ready. B2 reused the
  saved AI answers, so it cost nothing. B1 (plain LLM) is written but not run.
- **For the labels:** `check_labels.py` finds blanks and copying mistakes; `final_results.py` compares all systems and
  refuses to run until all 40 sheets are complete.
- **Fixed:** the command line read the spending limit and speed from `.env` too late and used the defaults.
- 59 tests passed at this point, and the frozen method files had not changed.
- **Not done:** labels, accuracy, B1, repeat runs.

**Later the same day: difficult inputs**

- **Tried to break the program** with odd files, links and AI answers. Fixed: pasted text with single line breaks lost its
  headings; short lines in text files could disappear; pages in older encodings turned "don't" into broken letters; errors
  showed program messages instead of plain words.
- **New:** PDF policies (`fetch.py`), clear refusals for scans, other languages and pages that are not policies (`intake.py`),
  and a quick check without AI (`dpdp-lens quick`, `quick.py`). The quick check gives no verdicts.
- **Change to the frozen method, made before any label exists:** one word alone, such as "data" or "5", is no longer accepted
  as proof (`MIN_WORDS` in `verify.py`). All 115 policies were run again from the saved answers: 0 of 2,645 verdicts changed.
  `data/frozen_method.txt` has the new fingerprint.
- The new code reads all 121 saved policies, and the text of each is the same as before.
- 93 tests pass.
