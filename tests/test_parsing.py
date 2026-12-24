from datetime import date

from dpdp_lens.dates import find_page_date, find_policy_date
from dpdp_lens.scope import classify_text, is_foreign_only, tag_paragraphs
from dpdp_lens.segment import Paragraph, segment


def by_text(paragraphs, needle):
    return next(p for p in paragraphs if needle in p.text)


# ------------------------------------------------------------ segmentation
def test_scripts_nav_and_footer_are_dropped(paragraphs):
    text = " ".join(p.text for p in paragraphs)
    assert "should be removed" not in text
    assert "Menu" not in text
    assert "© Example Bites" not in text


def test_heading_path_is_kept(paragraphs):
    p = by_text(paragraphs, "right to request erasure")
    assert p.heading_path == ["Privacy Policy", "Your Rights", "Residents of the European Economic Area"]


def test_bold_paragraph_is_treated_as_heading(paragraphs):
    p = by_text(paragraphs, "advertising partners")
    assert p.heading_path[-1] == "Sharing"
    assert not any(q.text == "Sharing" for q in paragraphs)


def test_list_items_are_merged_under_their_heading(paragraphs):
    p = by_text(paragraphs, "Device identifiers")
    assert p.heading_path[-1] == "Information We Collect"


def test_long_paragraph_is_split():
    long = " ".join(["This is one sentence about data."] * 80)
    out = segment(f"<html><body><h1>T</h1><p>{long}</p></body></html>", "html")
    assert len(out) > 1 and all(len(p.text) <= 1500 for p in out)


def test_plain_text_input():
    text = "Privacy Policy\n\nWe collect your name and phone number.\n\nYour Rights\n\nYou may delete your account."
    out = segment(text, "text")
    assert [p.heading_path for p in out] == [["Privacy Policy"], ["Your Rights"]]


# ------------------------------------------------------------------- scope
def test_eea_section_is_foreign_only(paragraphs):
    assert by_text(paragraphs, "right to request erasure").scope == "eu_uk"


def test_all_users_section_is_global(paragraphs):
    assert by_text(paragraphs, "update your profile").scope == "global"


def test_restriction_in_text():
    label, _ = classify_text("If you are a California resident, you may opt out of the sale of data.")
    assert label == "us_state"
    label, _ = classify_text("EEA residents may object to processing.")
    assert label == "eu_uk"


def test_india_heading_overrides_nothing_foreign():
    ps = tag_paragraphs([Paragraph("P1", "You may request deletion.", ["Your Rights", "Users in India"])])
    assert ps[0].scope == "india" and not is_foreign_only(ps[0])


def test_lowercase_words_do_not_trigger_foreign():
    ps = tag_paragraphs([Paragraph("P1", "Contact us and tell us your queries in our menu.", ["Help"])])
    assert ps[0].scope == "global"


def test_general_mention_of_gdpr_is_not_a_restriction():
    label, _ = classify_text("Our practices are inspired by global laws such as the GDPR.")
    assert label is None


# ------------------------------------------------------------------- dates
def test_dates_in_indian_formats():
    assert find_policy_date("Last updated: 5th January, 2022")[0] == date(2022, 1, 5)
    assert find_policy_date("Effective Date: 12/03/2024")[0] == date(2024, 3, 12)       # DD/MM/YYYY
    assert find_policy_date("Last Updated on March 12, 2024")[0] == date(2024, 3, 12)
    assert find_policy_date("Updated as of 2025-11-14.")[0] == date(2025, 11, 14)
    assert find_policy_date("Last revised: Nov 2025")[0] == date(2025, 11, 1)


def test_latest_cue_wins_and_missing_date():
    d, _ = find_policy_date("Effective from 1 Jan 2021. Last updated 2 Feb 2024.")
    assert d == date(2024, 2, 2)
    assert find_policy_date("No date here.")[0] is None


def test_date_inside_a_heading_is_found():
    from dpdp_lens.segment import text_with_headings
    ps = [Paragraph("P1", "This policy describes how we process data.", ["Privacy policy", "Updated 15 May 2026"])]
    assert find_policy_date(text_with_headings(ps))[0] == date(2026, 5, 15)


def test_hyphenated_and_modified_dates():
    assert find_policy_date("Last updated: 24-August-2026")[0] == date(2026, 8, 24)
    assert find_policy_date("Modified on: 30-January-2023")[0] == date(2023, 1, 30)
    assert find_policy_date("Last Updated on 11 th September 2025")[0] == date(2025, 9, 11)


def test_page_date_outside_body_but_not_in_site_footer():
    banner = "<body><b>Effective Date: 10 June 2025</b><main><p>Policy</p></main></body>"
    footer = "<body><main><p>Policy</p></main><footer>Last Updated: December 9, 2026</footer></body>"
    assert find_page_date(banner)[0] == date(2025, 6, 10)
    assert find_page_date(footer)[0] is None
