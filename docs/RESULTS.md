# Results

> **Project:** DPDP-Lens: Evidence-Verified LLM Auditing of Privacy Policies under India's DPDP Act, 2023

Built from the files in `data/`. **No accuracy figure exists yet**, because no policy has been labelled by a person.

## 1. Policy scan (fixed rules, no AI)
149 apps listed, 121 policies collected, 115 distinct. The scan shows what a policy mentions, not whether the law is obeyed.

| Policies that... | Number of 115 |
|---|---|
| Name the DPDP Act | 12 (10%) |
| Mention the Data Protection Board | 5 (4%) |
| Mention the right to nominate | 6 (5%) |
| Promise to tell users about a data breach | 10 (9%) |
| Mention withdrawing consent | 75 (65%) |
| Mention erasing data | 80 (70%) |
| Mention a grievance officer | 58 (50%) |
| Set the child age below 18 | 14 (12%) |
| Give named rights only to foreign residents | 1 (1%) |

## 2. Proof check (true and false quotes, seed 2026)
| Quote given to the check | Must | Tested | Correct before the fix | Correct after |
|---|---|---|---|---|
| Exact copy of a sentence | accept | 2,300 | 100% | 100% |
| One letter missing | accept | 2,295 | 100% | 99.2% |
| Sentence from another policy | reject | 2,298 | 99.5% | 99.7% |
| “will” changed to “will not” | reject | 897 | 4.0% | 100% |
| Number changed | reject | 155 | 0% | 100% |

Only these five kinds of change were tested. Run: `scripts/test_proof_check.py`.

## 3. Search (keyword search only, 243 cases)
| A right paragraph is in the | Cases |
|---|---|
| first result | 202 (83%) |
| first 3 | 227 (93%) |
| first 6 (used by us) | 236 (97%) |
| first 10 | 239 (98%) |

The cases were found with key-word patterns, which favours keyword search. Run: `scripts/test_search.py`.

## 4. AI audit, 10 trial policies
10 policies, one per sector; 210 AI answers; cost about 5 cents. The AI said “covered” (present or partial) 116 times. Our first word lists rejected 20 of these answers, but 13 of those quotes were good, so the lists were widened. After the change 109 are accepted and 7 are rejected (6 off-topic, 1 quote not found). These policies were used to improve the method, so this is not a performance figure.

## 5. AI audit, all 115 policies
115 policies and 2,415 AI answers. The AI said “covered” 1,373 times; our checks rejected 131 of these (9.5%): 27 quote not found word for word, 99 off-topic, 5 for foreign residents only. Of the 27 quotes not found word for word, 16 were real sentences that the AI had joined together, 8 were partly real, and 3 had no part in the policy. So few quotes were invented, and our check is strict about joined quotes.

**These are the tool’s answers. They have not been compared with human labels, so mistakes are possible and no accuracy is claimed.**

| ID | Requirement | Present | Partial | Absent | Unclear |
|---|---|---|---|---|---|
| N1 | Personal data collected is described | 97 | 12 | 2 | 4 |
| N2 | Purpose of processing is specified | 43 | 67 | 3 | 2 |
| N3 | How to withdraw consent is explained | 52 | 27 | 12 | 24 |
| N4 | Withdrawal is as easy as giving consent | 10 | 52 | 34 | 19 |
| N5 | Complaint to the Data Protection Board explained | 4 | 0 | 110 | 1 |
| N6 | Notice available in an Indian language | 5 | 4 | 106 | 0 |
| R1 | Right to access a summary of data | 37 | 25 | 44 | 9 |
| R2 | Right to correct and update data | 83 | 2 | 22 | 8 |
| R3 | Right to erase data | 67 | 18 | 24 | 6 |
| R4 | Right to nominate | 7 | 1 | 106 | 1 |
| R5 | Response time for rights requests | 14 | 27 | 72 | 2 |
| G1 | Grievance redressal mechanism | 70 | 3 | 25 | 17 |
| G2 | Contact person for data questions | 61 | 28 | 18 | 8 |
| D1 | Retention and erasure after purpose ends | 20 | 70 | 17 | 8 |
| D2 | Breach notification to users | 5 | 8 | 94 | 8 |
| D3 | Security safeguards described | 74 | 35 | 5 | 1 |
| D4 | Sharing with others disclosed | 62 | 40 | 11 | 2 |
| C1 | Verifiable parental consent for children | 18 | 27 | 70 | 0 |
| C2 | No tracking or targeted ads for children | 7 | 8 | 94 | 6 |
| C3 | Child means under 18 | 39 | 1 | 75 | 0 |
| S1 | Rights cover Indian users | 104 | 0 | 3 | 8 |
| T1 | Updated after the Act was passed | 44 | 0 | 8 | 63 |
| T2 | Mentions the DPDP Act | 11 | 1 | 103 | 0 |

Mean readiness score by sector (present = 1, partial = 0.5):

| Sector | Policies | Mean readiness |
|---|---|---|
| lending investing | 13 | 54% |
| gaming | 11 | 49% |
| ecommerce | 11 | 46% |
| health | 14 | 46% |
| mobility | 11 | 44% |
| education | 14 | 44% |
| social media | 12 | 44% |
| food | 9 | 41% |
| payments | 12 | 39% |
| government | 8 | 26% |
