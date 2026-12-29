# Labelling guide

> **Project:** DPDP-Lens: Evidence-Verified LLM Auditing of Privacy Policies under India's DPDP Act, 2023

Human labels are the answer key that every system is measured against. They must be made by a person who has **not**
seen any tool output for that policy. Never fill a sheet with AI answers.

## Steps for one policy (about 30–40 minutes)

1. Open the sheet in `data/labels/pilot/` or `data/labels/main/`.
2. Read the whole `Policy` tab once.
3. In the `Labels` tab, choose one verdict per question.
4. For `present` or `partial`, write the paragraph number and copy the proof sentence exactly.
5. If you hesitate, choose the best verdict and explain in `Note`. Do not leave a verdict empty.
6. Run `python scripts/check_labels.py data/labels/pilot` (or `main`). It finds blanks and proof sentences that were not
   copied exactly. It never changes a sheet and never shows the tool's answers.

## Verdicts

| Verdict | Use when |
|---|---|
| present | The policy clearly says it, and it covers Indian users |
| partial | It says part of it, or only in vague words |
| absent | You read the whole policy and it is not there |
| not_applicable | The question cannot apply to this app (rare) |
| unclear | The text contradicts itself or cannot be understood |

## General rules

1. **Judge the text only.** Do not use what you know about the company or the app.
2. **No proof sentence, no `present`.**
3. **Foreign-only text does not count** for N3, N4 and R1–R4. "If you live in California, you may…" is `absent`
   for an Indian user unless another sentence covers everyone.
4. **A mention is not a commitment.** "We are not liable for a breach" is not breach notification (D2 is
   `partial` at most, because breaches are mentioned without a promise to tell users).
5. **Links do not count** unless the linked text is in the `Policy` tab.

## Traps seen in the real policies (scan of 115 policies, 11 Dec 2026)

| Item | Looks like a match | Correct reading |
|---|---|---|
| N5 | "European Data Protection Board" | Not India's Board: `partial` at most |
| R4 | "arbitrator to be nominated by the Lender" | Not nomination under s.14: `absent` |
| R4 | "nominee" in an insurance or bank policy | Account nominee, not data rights: `absent` |
| D2 | "the organisation shall notify UIDAI" | Users are not told: `partial` at most |
| D2 | "You must notify us of any breach of your password" | The user's duty, not the company's: `partial` at most |
| D2 | "internal stakeholders and authorities shall be informed" | Users are not named: `partial` |
| C3 | "under 13" only in a section for US users, 18 elsewhere | Use the age that applies in India: `present` |
| C3 | "under the age of 13" for everyone | Below 18: `absent` |
| N6 | "Hindi" in the website's menu | The menu is not the policy. `partial` if it switches the policy page; add a note |
| N4 | "Uninstall the app to withdraw consent" | Harder than giving consent: `partial` |

## Order of work

1. Label the 5 **pilot** policies. Update this guide where a rule was unclear.
2. Freeze this guide and the tool (tag `v0.2-frozen`).
3. Label the 40 **main** policies.
4. About two weeks later, label 8 random main policies again without looking at the first labels, to measure
   consistency. If a second person labels some policies, record who labelled which.
5. Run `python scripts/final_results.py`. It compares every system with the labels and refuses to run on half of the data.
