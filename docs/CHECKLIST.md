# The DPDP-Lens checklist (v0.2.0)

> **Project:** DPDP-Lens: Evidence-Verified LLM Auditing of Privacy Policies under India's DPDP Act, 2023

> Generated from `src/dpdp_lens/checklists/dpdp.yaml` by `scripts/make_checklist_doc.py`. Do not edit by hand; edit the YAML and regenerate.

**23 requirements.** 19 come from the law (statutory) and 4 are measurements this project adds (derived).

All legal references were checked against the official Gazette text by a student, not a lawyer. See [law/review.md](law/review.md).

## How to read this

| Column | Meaning |
|---|---|
| **ID** | Short code used in reports (N = notice, R = rights, G = grievance, D = data handling, C = children, S = scope, T = time/currency) |
| **Checked by** | `AI + proof` = the model decides and must quote the policy; `rule` = computed by code |
| **India-only right** | ✔ = a right found only in an EU/UK/US-state section does **not** count |
| **Law** | Section of the Act (`Act s.`) or rule of the Rules (`Rules r.`); ⏳ = not yet verified |

## Notice: what the policy must tell users

### N1. Personal data collected is described

**Question asked:** Does the policy describe which personal data the company collects?

| | |
|---|---|
| **Type** | statutory |
| **Checked by** | AI + proof |
| **India-only right** | — |
| **Law** | Act s.5(1)(i); Rules r.3(b)(i) |
| **✅ Present if** | Lists the kinds of personal data collected (e.g. name, phone, location, payment data). |
| **🟡 Partial if** | Mentions collecting "information" only in vague terms with no categories. |
| **Search words** | information we collect, personal data we collect, data we collect, categories of personal information, name email phone number location |

### N2. Purpose of processing is specified

**Question asked:** Does the policy state the specific purposes for which personal data is processed?

| | |
|---|---|
| **Type** | statutory |
| **Checked by** | AI + proof |
| **India-only right** | — |
| **Law** | Act s.5(1)(i); Rules r.3(b)(ii) |
| **✅ Present if** | States concrete purposes (e.g. to deliver orders, to process payments) linked to the data. |
| **🟡 Partial if** | Only generic purposes such as "to improve our services" or "for business purposes". |
| **Search words** | how we use your information, purpose of processing, we use your personal data to, why we collect |

### N3. How to withdraw consent is explained

**Question asked:** Does the policy tell users how they can withdraw their consent?

| | |
|---|---|
| **Type** | statutory |
| **Checked by** | AI + proof |
| **India-only right** | ✔ |
| **Law** | Act s.5(1)(ii) read with s.6(4) |
| **✅ Present if** | Describes a way to withdraw consent (setting, link, email, form). |
| **🟡 Partial if** | Says consent can be withdrawn but gives no way to do it. |
| **Search words** | withdraw consent, withdraw your consent, revoke consent, opt out, unsubscribe |

### N4. Withdrawal is as easy as giving consent

**Question asked:** Is the way to withdraw consent concrete and comparably easy to giving consent (for example an in-app setting or direct link), rather than a burdensome process?

| | |
|---|---|
| **Type** | statutory |
| **Checked by** | AI + proof |
| **India-only right** | ✔ |
| **Law** | Act s.6(4); Rules r.3(c)(i) |
| **✅ Present if** | An in-app/online control or direct link to withdraw, without extra hurdles. |
| **🟡 Partial if** | Only by writing to an email/postal address, or with conditions. |
| **Search words** | withdraw consent at any time, as easily as, settings, manage permissions, opt out link |

### N5. Complaint to the Data Protection Board explained

**Question asked:** Does the policy tell users they can complain to the Data Protection Board of India, and how?

| | |
|---|---|
| **Type** | statutory |
| **Checked by** | AI + proof |
| **India-only right** | — |
| **Law** | Act s.5(1)(iii) |
| **✅ Present if** | Names the Data Protection Board (of India) as a place to complain. |
| **🟡 Partial if** | Mentions a regulator or "relevant authority" without naming the Board. |
| **Search words** | Data Protection Board, complaint to the Board, lodge a complaint with, supervisory authority, regulator |

### N6. Notice available in an Indian language

**Question asked:** Does the policy say it is available in Hindi or another language of the Eighth Schedule of the Constitution, or offer a language choice?

| | |
|---|---|
| **Type** | statutory |
| **Checked by** | AI + proof |
| **India-only right** | — |
| **Law** | Act s.5(3) |
| **✅ Present if** | States availability in an Indian language or links to such a version. |
| **🟡 Partial if** | Mentions translations without naming Indian languages. |
| **Search words** | available in Hindi, language, translation, Eighth Schedule, regional language, vernacular, Tamil, Telugu, Bengali, Marathi, Kannada, Malayalam, Gujarati |

## Rights: what users can ask for

### R1. Right to access a summary of data

**Question asked:** Does the policy tell users they can obtain a summary of their personal data being processed (or a copy) and with whom it was shared?

| | |
|---|---|
| **Type** | statutory |
| **Checked by** | AI + proof |
| **India-only right** | ✔ |
| **Law** | Act s.11(1)(a) |
| **✅ Present if** | States a right to access/obtain information about one's data. |
| **🟡 Partial if** | Access is mentioned only as "contact us for questions". |
| **Search words** | right to access, access your personal data, copy of your data, summary of personal data, request information |

### R2. Right to correct and update data

**Question asked:** Does the policy tell users they can correct, complete or update their personal data?

| | |
|---|---|
| **Type** | statutory |
| **Checked by** | AI + proof |
| **India-only right** | ✔ |
| **Law** | Act s.12(1), s.12(2) |
| **✅ Present if** | States a right/way to correct or update data. |
| **Search words** | correct your data, update your information, rectification, inaccurate data, edit your profile |

### R3. Right to erase data

**Question asked:** Does the policy tell users they can have their personal data erased (deleted), and how?

| | |
|---|---|
| **Type** | statutory |
| **Checked by** | AI + proof |
| **India-only right** | ✔ |
| **Law** | Act s.12(1), s.12(3) |
| **✅ Present if** | States a right/way to delete data or the account. |
| **🟡 Partial if** | Deletion possible only by closing the account with no description of the data removed. |
| **Search words** | delete your data, erasure, delete your account, right to be forgotten, remove your information |

### R4. Right to nominate

**Question asked:** Does the policy tell users they can nominate another person to exercise their rights in case of death or incapacity?

| | |
|---|---|
| **Type** | statutory |
| **Checked by** | AI + proof |
| **India-only right** | ✔ |
| **Law** | Act s.14(1) |
| **✅ Present if** | Mentions nomination of another individual. |
| **Search words** | nominate, nominee, nomination, in the event of death or incapacity, legal heir |

### R5. Response time for rights requests

**Question asked:** Does the policy state the time within which the company will respond to rights or grievance requests?

| | |
|---|---|
| **Type** | statutory |
| **Checked by** | AI + proof |
| **India-only right** | — |
| **Law** | Rules r.14(3) |
| **✅ Present if** | States a response period (the Rules set a maximum of 90 days for grievances). |
| **🟡 Partial if** | Promises a response "promptly" or "as soon as possible" without a period. |
| **Search words** | within days, respond to your request, response time, we will respond within, 30 days, 90 days |

## Grievance: whom to contact and complain to

### G1. Grievance redressal mechanism

**Question asked:** Does the policy describe how users can raise a grievance about their personal data with the company?

| | |
|---|---|
| **Type** | statutory |
| **Checked by** | AI + proof |
| **India-only right** | — |
| **Law** | Act s.8(10), s.13 |
| **✅ Present if** | Describes a grievance process or a grievance officer. |
| **Search words** | grievance officer, grievance redressal, complaints, raise a grievance, contact us about privacy |

### G2. Contact person for data questions

**Question asked:** Does the policy publish the business contact details of a Data Protection Officer or a person who can answer questions about personal data processing?

| | |
|---|---|
| **Type** | statutory |
| **Checked by** | AI + proof |
| **India-only right** | — |
| **Law** | Act s.8(9); Rules r.9 |
| **✅ Present if** | Gives a named role (DPO, grievance officer, privacy officer) with contact details. |
| **🟡 Partial if** | Only a generic support email/phone with no privacy role. |
| **Search words** | Data Protection Officer, DPO, grievance officer, privacy officer, nodal officer, questions about this policy contact |

## Data handling: keeping, protecting and sharing data

### D1. Retention and erasure after purpose ends

**Question asked:** Does the policy say how long personal data is kept and that it is erased when no longer needed for the purpose?

| | |
|---|---|
| **Type** | statutory |
| **Checked by** | AI + proof |
| **India-only right** | — |
| **Law** | Act s.8(7); Rules r.8(1), r.8(3) |
| **✅ Present if** | States retention periods or the rule that data is erased when the purpose is served. |
| **🟡 Partial if** | Says data is kept "as long as necessary" with no erasure commitment. |
| **Search words** | data retention, how long we keep, retain your information, delete when no longer needed, retention period |

### D2. Breach notification to users

**Question asked:** Does the policy say the company will inform affected users (and the Board) of a personal data breach?

| | |
|---|---|
| **Type** | statutory |
| **Checked by** | AI + proof |
| **India-only right** | — |
| **Law** | Act s.8(6); Rules r.7(1), r.7(2) |
| **✅ Present if** | Commits to notifying users of a breach. |
| **🟡 Partial if** | Mentions breaches without a commitment to notify users. |
| **Search words** | data breach, personal data breach, notify you, security incident, unauthorized access |

### D3. Security safeguards described

**Question asked:** Does the policy describe security safeguards used to protect personal data? (This checks the text only, not real security.)

| | |
|---|---|
| **Type** | statutory |
| **Checked by** | AI + proof |
| **India-only right** | — |
| **Law** | Act s.8(5); Rules r.6(1) |
| **✅ Present if** | Names concrete measures (encryption, access control, etc.). |
| **🟡 Partial if** | Only "we take reasonable security measures". |
| **Search words** | security, encryption, safeguards, protect your information, access controls |

### D4. Sharing with others disclosed

**Question asked:** Does the policy disclose the categories of other companies or processors with whom personal data is shared?

| | |
|---|---|
| **Type** | statutory |
| **Checked by** | AI + proof |
| **India-only right** | — |
| **Law** | Act s.11(1)(b) |
| **✅ Present if** | Lists categories or names of recipients (payment processors, delivery partners, advertisers...). |
| **🟡 Partial if** | Says data "may be shared with third parties" with no categories. |
| **Search words** | share your information, third parties, service providers, disclose, partners, processors |

## Children (under 18)

### C1. Verifiable parental consent for children

**Question asked:** Does the policy require verifiable consent of a parent or lawful guardian before processing a child's personal data?

| | |
|---|---|
| **Type** | statutory |
| **Checked by** | AI + proof |
| **India-only right** | — |
| **Law** | Act s.9(1); Rules r.10(1) |
| **✅ Present if** | States that parental consent is obtained (and verified) for children. |
| **🟡 Partial if** | Asks children to "get permission" with no verification, or only says children may not use the service. |
| **➖ Not applicable** | Never; the Act's child definition (under 18) makes this relevant to any consumer service. |
| **Search words** | children, minors, under the age of, parental consent, parent or guardian |

### C2. No tracking or targeted ads for children

**Question asked:** Does the policy commit not to track, behaviourally monitor or target advertising at children?

| | |
|---|---|
| **Type** | statutory |
| **Checked by** | AI + proof |
| **India-only right** | — |
| **Law** | Act s.9(3) |
| **✅ Present if** | Explicitly excludes tracking/behavioural monitoring/targeted ads for children. |
| **Search words** | children advertising, targeted advertising, behavioural monitoring, tracking children, minors ads |

### C3. Child means under 18

**Question asked:** Does the policy treat a person under 18 as a child (as the Act does), rather than using a lower age such as 13 or 16?

| | |
|---|---|
| **Type** | derived |
| **Checked by** | AI + proof |
| **India-only right** | — |
| **Law** | Act s.2(f) definition of child |
| **✅ Present if** | Uses 18 as the age of a child/minor. |
| **❌ Absent if** | Uses a lower threshold (13, 16) or no age at all. |
| **Search words** | under the age of 18, under 13, under 16, minor, years of age |

## Scope: do the rights cover Indian users?

### S1. Rights cover Indian users

**Question asked:** Are users' data rights offered to all users (or to Indian users), rather than only to residents of the EU/UK/California or another foreign jurisdiction?

| | |
|---|---|
| **Type** | derived |
| **Checked by** | rule |
| **India-only right** | — |
| **Law** | derived (not a legal duty by itself) |
| **✅ Present if** | Rights are stated generally or explicitly for India. |
| **❌ Absent if** | Rights appear only in sections limited to foreign residents. |
| **Search words** | your rights, if you are a resident of, EEA residents, California residents, GDPR, India |

## Currency: is the policy up to date?

### T1. Updated after the Act was passed

**Question asked:** Does the policy show a last-updated or effective date on or after 11 August 2023 (when the Act was enacted)?

| | |
|---|---|
| **Type** | derived |
| **Checked by** | rule |
| **India-only right** | — |
| **Law** | derived (not a legal duty by itself) |
| **✅ Present if** | Shows such a date. |
| **❌ Absent if** | Shows an earlier date. |
| **❔ Unclear if** | Shows no date. |
| **Search words** | last updated, effective date, updated on, revised |

### T2. Mentions the DPDP Act

**Question asked:** Does the policy refer to the Digital Personal Data Protection Act, 2023 (or the DPDP Rules)?

| | |
|---|---|
| **Type** | derived |
| **Checked by** | AI + proof |
| **India-only right** | — |
| **Law** | derived (not a legal duty by itself) |
| **✅ Present if** | Names the DPDP Act or Rules. |
| **🟡 Partial if** | Refers only to the IT Act 2000 / SPDI Rules 2011. |
| **Search words** | Digital Personal Data Protection Act, DPDP, Information Technology Act, SPDI Rules, applicable law |

## Summary table

| ID | Requirement | Type | Checked by | India-only right |
|---|---|---|---|---|
| N1 | Personal data collected is described | statutory | AI + proof |  |
| N2 | Purpose of processing is specified | statutory | AI + proof |  |
| N3 | How to withdraw consent is explained | statutory | AI + proof | ✔ |
| N4 | Withdrawal is as easy as giving consent | statutory | AI + proof | ✔ |
| N5 | Complaint to the Data Protection Board explained | statutory | AI + proof |  |
| N6 | Notice available in an Indian language | statutory | AI + proof |  |
| R1 | Right to access a summary of data | statutory | AI + proof | ✔ |
| R2 | Right to correct and update data | statutory | AI + proof | ✔ |
| R3 | Right to erase data | statutory | AI + proof | ✔ |
| R4 | Right to nominate | statutory | AI + proof | ✔ |
| R5 | Response time for rights requests | statutory | AI + proof |  |
| G1 | Grievance redressal mechanism | statutory | AI + proof |  |
| G2 | Contact person for data questions | statutory | AI + proof |  |
| D1 | Retention and erasure after purpose ends | statutory | AI + proof |  |
| D2 | Breach notification to users | statutory | AI + proof |  |
| D3 | Security safeguards described | statutory | AI + proof |  |
| D4 | Sharing with others disclosed | statutory | AI + proof |  |
| C1 | Verifiable parental consent for children | statutory | AI + proof |  |
| C2 | No tracking or targeted ads for children | statutory | AI + proof |  |
| C3 | Child means under 18 | derived | AI + proof |  |
| S1 | Rights cover Indian users | derived | rule |  |
| T1 | Updated after the Act was passed | derived | rule |  |
| T2 | Mentions the DPDP Act | derived | AI + proof |  |
