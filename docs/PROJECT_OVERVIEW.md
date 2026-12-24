# DPDP-Lens: Project Overview

## Project title

# **DPDP-Lens: Evidence-Verified LLM Auditing of Privacy Policies under India's DPDP Act, 2023**

| Use | Title |
|---|---|
| Repository and paper | **DPDP-Lens: Evidence-Verified LLM Auditing of Privacy Policies under India's DPDP Act, 2023** |
| Optional hook for a conference paper only | *No Quote, No Credit:* Evidence-Verified LLM Auditing of Privacy Policies under India's DPDP Act, 2023 |

**Why this title:** "Evidence-Verified" names our main advantage over the closest prior work (APLiance, which
does not verify its evidence); it describes what is built and tested, not a result still to be measured; and it
carries the key search words (LLM, auditing, privacy policies, DPDP Act). The name and both versions were checked
online on 4 Dec 2026 and are not used by any other paper or tool found.

---

> **One line:** DPDP-Lens is an AI tool that reads an Indian app's privacy policy and checks whether it follows
> India's new data protection law (the DPDP Act, 2023), and it **must show proof from the policy for every answer**.
> We use it to measure how ready India's popular apps are before the law's deadline in May 2027.

---

## 1. The problem

When you install an app, it asks you to accept its **Privacy Policy**. Almost nobody reads it, because it is
long and hard to understand. Inside, the app explains what personal data it takes (name, phone, location,
payments) and what it does with that data.

India passed a law to protect people's personal data:

| | |
|---|---|
| **Law** | Digital Personal Data Protection Act, 2023 ("DPDP Act") |
| **Passed by Parliament** | 11 August 2023 |
| **Detailed rules** | DPDP Rules, 2025, notified 13–14 November 2025 |
| **When the main duties apply** | About **13 May 2027** (companies got 18 months to prepare) |
| **Maximum penalties** | Up to ₹250 crore (security failure), ₹200 crore (not reporting a breach, children's data rules) |

The law says every app must clearly tell users what data it collects and why, how to withdraw consent, how to
delete or correct data, whom to complain to, how children's data is protected, and more.

**The gap:** nobody knows how many Indian apps are ready. A lawyer needs hours to check one policy, and there
are thousands of apps.

---

## 2. Our solution

DPDP-Lens checks a privacy policy automatically against a list of **23 requirements** taken from the law
(see [CHECKLIST.md](CHECKLIST.md)). For each requirement it gives:

| Verdict | Meaning |
|---|---|
| ✅ `present` | The policy clearly does what the law asks |
| 🟡 `partial` | The policy mentions it, but vaguely or incompletely |
| ❌ `absent` | The policy does not do it |
| ➖ `not_applicable` | The requirement does not apply to this app |
| ❔ `unclear` | The tool could not decide safely |

Every ✅ or 🟡 **must quote the exact sentence from the policy** as proof.

### Example report card

```
App: Example food app            Policy date: 5 Jan 2022           Readiness: 38%
---------------------------------------------------------------------------------
✅ N1  Personal data described     "We collect your name, mobile number, email..."
✅ G2  Grievance contact           "contact our Grievance Officer, Ms. A. Example..."
❌ R3  Right to erase data         Only offered to "residents of the EEA" (foreign_scope_only)
❔ N5  Complaint to the Board      AI's quote was not found in the policy -> unclear
❌ T1  Updated after the Act       Last updated 5 Jan 2022, before 11 Aug 2023
```

---

## 3. What makes it different (why this is research, not just an app)

### Closest existing work (found on 4 Dec 2026)
- **US and EU laws:** AI audits of privacy policies exist for the CCPA (PrivAudit) and for policy vs Google Play
  "data safety" labels across thousands of apps (Disclosure Divergence, PoPETs 2026; PolicyGapper; PrivPRISM).
- **India's DPDP Act: APLiance** (Dhakar, Sural and Sinha, IIT Kharagpur and Rutgers, arXiv:2604.10832,
  April 2026). An LLM reads a privacy policy and fills a fixed set of attributes; hand-written access-control
  (ABAC) rules then decide compliance. They tested **25 policies**, covered **Sections 1 to 7 of the Act only**
  (consent and notice), reported 94.5% attribute accuracy against their own labels, found **no policy fully
  compliant**, and released a browser extension. **This is the closest prior work, and we must cite it and
  compare against it.**

### What DPDP-Lens adds beyond APLiance

| # | Our contribution | APLiance (closest prior work) |
|---|---|---|
| 1 | **Verified evidence.** Every "yes" must quote the policy word for word, and code checks that the quote exists. Made-up quotes are caught and counted. | The model gives a justification per attribute; quotes are not required or checked. |
| 2 | **Wider legal coverage.** Notice and consent **plus** rights (access, correction, erasure, nomination: Sections 11–14), grievance redressal, retention and erasure, breach notification, security (Section 8), children under 18 (Section 9) and the **DPDP Rules, 2025**. | Sections 1–7 of the Act only. |
| 3 | **Foreign-only rights check.** Rights offered only to EU/UK/US residents do not count for Indian users. | Not covered. |
| 4 | **Larger, sector-level study.** About 150 popular Indian apps across 10 sectors, with snapshots and fingerprints, giving readiness numbers per sector and per requirement. | 25 anonymised policies. |
| 5 | **Head-to-head evaluation.** We compare against keyword rules, a plain LLM, and an APLiance-style attribute-plus-rules baseline on the same hand-labelled policies, measuring false "compliant" verdicts. | Compared with direct prompting only. |
| 6 | **Fully open:** tool, checklist, policy list, hashes and labels. | Browser extension and backend code linked; dataset release not stated. |

Contribution 3 is only worth highlighting if the study finds enough foreign-only cases. The 4-policy pilot found
none, so we will report it as a finding only if the data supports it.

## 4. How it works (simple view)

```
 Privacy policy link
        │
        ▼
 1. Download the page and save a copy (with a fingerprint, so results can be checked later)
        │   if the page is built by JavaScript, open it in a hidden Chrome browser first
        ▼
 2. Split it into paragraphs, remembering each paragraph's section heading
        ▼
 3. Mark each paragraph's region: global / India / EU-UK / US state / other country
        ▼
 4. For each of the 23 requirements: find the 6 most relevant paragraphs
        (keyword search + meaning search, combined)
        ▼
 5. Ask the AI (GPT-4o-mini): verdict + exact quotes
        ▼
 6. Program checks:  quote really in the policy?   about the right topic?   right only for foreigners?
        ▼
 7. Report card (web page + JSON data + Markdown)
```

The detailed technical version is in [ARCHITECTURE.md](ARCHITECTURE.md).

---

## 5. The research questions

| | Question | What we measure |
|---|---|---|
| **RQ1** | How ready are popular Indian apps for the DPDP Act? | Readiness score per app, per requirement, per sector |
| **RQ2** | Does forcing checked proof make the AI more accurate? | Compare with keyword search and "plain ChatGPT"; main number = **false compliance rate** (AI says ✅ when the true answer is ❌) |
| **RQ3** | How many apps give rights only to EU or US users? | Count of `foreign_scope_only` cases |
| **RQ4** | How many policies are available in Indian languages? | Count of N6 ✅ |

Full method: [METHODOLOGY.md](METHODOLOGY.md).

---

## 6. Expected outputs

1. **Open-source tool** (this repository), Apache-2.0 licence.
2. **Checklist** of 23 DPDP requirements, each linked to the law (to be verified against the official Gazette).
3. **Dataset** of about 150 Indian app privacy policies, saved with date and fingerprint.
4. **Answer key**: about 40 policies labelled by hand, with proof sentences.
5. **Results**: readiness numbers by sector, comparison with baselines, foreign-only and language findings.
6. **Demo**: paste a link, get a report card.
7. **Report and paper draft**, for example for the NLLP workshop (Natural Legal Language Processing).

---

## 7. Honest limits

- It checks what the policy **says**, not what the app actually **does**.
- It is **not legal advice**. It is a readiness check.
- Most duties apply from May 2027, so today we measure **readiness, not violations**.
- The checklist is our reading of the law and must be checked against the official text and by a lawyer.
- If search misses the right paragraph, the AI may wrongly say ❌. We measure how often this happens.

---

## 8. Where things are

| Document | What it explains |
|---|---|
| [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) | This file: what and why |
| [CHECKLIST.md](CHECKLIST.md) | All 23 requirements in plain words, with the law sections |
| [ARCHITECTURE.md](ARCHITECTURE.md) | How the code works, file by file |
| [METHODOLOGY.md](METHODOLOGY.md) | The research method: data, baselines, metrics, statistics |
| [ROADMAP.md](ROADMAP.md) | The week-by-week plan and what is done |
| [PROGRESS_LOG.md](PROGRESS_LOG.md) | Dated record of work done and findings |
| [RESULTS.md](RESULTS.md) | Every result measured so far, with its limits |
| [GLOSSARY.md](GLOSSARY.md) | Meaning of every term used |
| [law/README.md](law/README.md) | How to get and use the official legal texts |
