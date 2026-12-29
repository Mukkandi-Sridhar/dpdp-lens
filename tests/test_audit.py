import pytest

from dpdp_lens.audit import AuditConfig, audit_paragraphs
from dpdp_lens.baselines import keyword_baseline
from dpdp_lens.llm import parse_json
from dpdp_lens.report import to_html, to_markdown
from dpdp_lens.segment import Paragraph, segment
from dpdp_lens.verify import check, locate_quote

ERASURE_QUOTE = "you have the right to request erasure of your personal data"


def present(pid, quote, **kw):
    return {"verdict": "present", "evidence": [{"paragraph_id": pid, "quote": quote}],
            "applies_to": "all_users", "rationale": "found", "confidence": "high", **kw}


# ----------------------------------------------------------- checklist
def test_checklist_ids_unique_and_statutory_items_cite_law(checklist):
    ids = [r.id for r in checklist.requirements]
    assert len(ids) == len(set(ids))
    for r in checklist.requirements:
        if r.kind == "statutory":
            assert r.legal_basis, r.id
        if r.method == "llm":
            assert r.queries and r.question, r.id


def test_every_legal_reference_is_checked_against_the_gazette(checklist):
    # Act and Rules both checked on 2026-12-11 (docs/law/review.md).
    refs = [b for r in checklist.requirements for b in r.legal_basis]
    assert len(refs) == 28 and all(b.verified for b in refs)


# ------------------------------------------------------------ quote check
def test_exact_quote_ignoring_case_and_punctuation(paragraphs):
    ev = locate_quote("You have the right to request ERASURE of your personal data", paragraphs)
    assert ev.match == "exact" and ev.scope == "eu_uk"


def test_quote_found_even_if_model_cites_wrong_paragraph(paragraphs):
    ev = locate_quote(ERASURE_QUOTE, paragraphs, cited_id="P001")
    assert ev.match == "exact" and ev.paragraph_id != "P001"


def test_fuzzy_quote_with_small_typo(paragraphs):
    ev = locate_quote("We use your personal data to deliver your order, to process payments", paragraphs)
    assert ev.match == "fuzzy" and ev.score >= 95


@pytest.mark.parametrize("real, changed", [
    ("We will share your personal data with our delivery partners in India.",
     "We will not share your personal data with our delivery partners in India."),
    ("We delete your account data within 30 days of receiving your request.",
     "We delete your account data within 90 days of receiving your request."),
])
def test_quote_with_changed_meaning_is_rejected(real, changed):
    # Both sentences are more than 95% similar, so similarity alone would accept the changed one.
    paragraphs = [Paragraph(id="P001", text="Welcome. " + real + " Thank you for reading.")]
    assert locate_quote(real, paragraphs).match == "exact"
    assert locate_quote(changed, paragraphs).match == "not_found"


def test_invented_quote_is_rejected(checklist, paragraphs):
    out = present("P003", "You may complain to the Data Protection Board of India at any time.")
    c = check(checklist.get("N5"), out, paragraphs)
    assert c.verdict == "unclear" and "unverified_evidence" in c.flags


def test_present_without_any_quote_is_rejected(checklist, paragraphs):
    c = check(checklist.get("N1"), {"verdict": "present", "evidence": []}, paragraphs)
    assert c.verdict == "unclear"


def test_quote_check_can_be_switched_off_for_ablation(checklist, paragraphs):
    out = present("P003", "You may complain to the Data Protection Board of India at any time.")
    assert check(checklist.get("N5"), out, paragraphs, quote_check=False).verdict == "present"


# ------------------------------------------------------------ topic check
def test_true_quote_about_another_topic_is_not_proof(checklist, paragraphs):
    # The sentence is really in the policy, but it says nothing about the Data Protection Board.
    out = present("P003", "We collect your name, mobile number, email address")
    c = check(checklist.get("N5"), out, paragraphs)
    assert c.verdict == "unclear" and "off_topic_evidence" in c.flags
    assert check(checklist.get("N5"), out, paragraphs, topic_check=False).verdict == "present"


def test_answer_wrapped_in_code_marks_is_read():
    assert parse_json('```json\n{"verdict": "absent"}\n```') == {"verdict": "absent"}
    assert "_parse_error" in parse_json("I think it is present.")


# ------------------------------------------------------------ scope check
def test_eea_only_right_does_not_count_for_india(checklist, paragraphs):
    c = check(checklist.get("R3"), present("P009", ERASURE_QUOTE), paragraphs)
    assert c.verdict == "absent" and "foreign_scope_only" in c.flags


def test_scope_check_ignored_for_non_rights_items(checklist, paragraphs):
    # N1 is not an india_right item, so a quote from any section counts.
    c = check(checklist.get("N1"), present("P009", ERASURE_QUOTE), paragraphs, topic_check=False)
    assert c.verdict == "present"


def test_scope_check_can_be_switched_off(checklist, paragraphs):
    c = check(checklist.get("R3"), present("P009", ERASURE_QUOTE), paragraphs, scope_check=False)
    assert c.verdict == "present"


def test_bad_verdict_string_becomes_unclear(checklist, paragraphs):
    assert check(checklist.get("N1"), {"verdict": "yes!"}, paragraphs).verdict == "unclear"


# -------------------------------------------------------------- pipeline
@pytest.fixture
def result(checklist, policy_html, fake_llm):
    llm = fake_llm({
        "N1": present("P003", "We collect your name, mobile number, email address"),
        "R2": present("P010", "You can update your profile details at any time"),
        "R3": present("P009", ERASURE_QUOTE),
        "N5": present("P003", "Complaints may be sent to the Data Protection Board of India."),
        "G2": present("P013", "contact our Grievance Officer, Ms. A. Example, at grievance@example-bites.test"),
    })
    return audit_paragraphs(segment(policy_html, "html"), llm, checklist, AuditConfig(), source="fixture")


def items(result):
    return {i.id: i for i in result.items}


def test_pipeline_end_to_end(result, checklist):
    got = items(result)
    assert [i.id for i in result.items] == [r.id for r in checklist.requirements]
    assert got["N1"].verdict == "present"
    assert got["R2"].verdict == "present"
    assert got["R3"].verdict == "absent" and "foreign_scope_only" in got["R3"].flags
    assert got["N5"].verdict == "unclear"            # invented quote caught
    assert got["G2"].verdict == "present"
    assert got["T1"].verdict == "absent"             # 2022 policy, before the Act
    assert got["S1"].verdict == "absent"             # erasure only for EEA residents
    assert result.policy_date == "2022-01-05"
    assert result.scope_counts.get("eu_uk") == 1


def test_summary_and_reports(result):
    s = result.summary()
    assert s["foreign_scope_only"] == ["R3"]
    assert 0 < s["readiness_score"] < 1
    md, page = to_markdown(result), to_html(result)
    assert "Grievance Officer" in md and "not legal advice" in md
    assert "<table>" in page and "only for people in other countries" in page


def test_stability_vote_marks_disagreement_unclear(checklist, policy_html, fake_llm):
    absent = {"verdict": "absent", "evidence": []}
    flaky = [present("P010", "You can update your profile details at any time"), absent, absent]
    llm = fake_llm({"R2": flaky, "N1": [present("P003", "We collect your name")] * 3})
    r = audit_paragraphs(segment(policy_html, "html"), llm, checklist, AuditConfig(runs=3))
    got = items(r)
    assert got["R2"].verdict == "absent" and got["R2"].agreement == pytest.approx(2 / 3, abs=1e-3)
    assert "unstable" in got["R2"].flags
    assert got["N1"].verdict == "present" and got["N1"].agreement == 1.0
    llm_items = sum(1 for req in checklist.requirements if req.method == "llm")
    assert llm.stats["calls"] == 3 * llm_items


def test_bm25_only_mode_needs_no_embeddings(checklist, policy_html, fake_llm):
    llm = fake_llm()
    llm.embed = None  # would crash if called
    r = audit_paragraphs(segment(policy_html, "html"), llm, checklist, AuditConfig(embeddings=False))
    assert len(r.items) == len(checklist.requirements)


def test_keyword_baseline(checklist, paragraphs):
    b0 = keyword_baseline(paragraphs, checklist)
    assert b0["G1"] == "present"      # "grievance officer" appears
    assert b0["R4"] == "absent"       # nothing about nomination
