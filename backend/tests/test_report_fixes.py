"""Tests for the report/PDF fixes (task 5): filename, text wrapping, report date, guides."""
from datetime import date

from pypdf import PdfReader

from app.api.analyze import _report_filename
from app.services import pdf_report
from app.services.pdf_report import build_pdf


def _pdf_text_and_links(path: str) -> tuple[str, list[str]]:
    """Return the report's extracted text and the URLs of its clickable links."""
    reader = PdfReader(path)
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    links: list[str] = []
    for page in reader.pages:
        for annot in page.get("/Annots") or []:
            obj = annot.get_object()
            if obj.get("/Subtype") == "/Link":
                action = obj.get("/A") or {}
                uri = action.get("/URI")
                if uri:
                    links.append(str(uri))
    return text, links


def test_report_filename_uses_domain_and_date():
    name = _report_filename("https://nike.com/shoes")
    assert name == f"SEO_Report_nike.com_{date.today().isoformat()}.pdf"


def test_report_filename_handles_bare_domain():
    assert _report_filename("example.org").startswith("SEO_Report_example.org_")


def test_seo_guides_have_title_link_and_categories():
    assert len(pdf_report.SEO_GUIDES) == 3
    for guide in pdf_report.SEO_GUIDES:
        assert guide["title"] and guide["url"].startswith("http")
        assert guide["categories"]          # each guide maps to the issues it helps with


def test_relevant_guides_match_the_issues():
    # Only Meta & Social has an issue, so only the meta-tags guide is relevant.
    data = _sample_data("short")
    guides = pdf_report._relevant_guides(data)
    urls = [g["url"] for g in guides]
    assert any("meta-tags-guide" in u for u in urls)
    assert all("page-speed-guide" not in u for u in urls)
    assert all("technical-seo-checklist" not in u for u in urls)


def test_clean_report_has_no_guides():
    data = _sample_data("short")
    data["categories"][0]["checks"][0]["status"] = "Passed"
    data["meta"] = {"checks_total": 1, "checks_passed": 1, "checks_warned": 0,
                    "checks_failed": 0, "response_time_ms": 100}
    assert pdf_report._relevant_guides(data) == []


def _sample_data(message: str) -> dict:
    return {
        "url": "https://x.com",
        "score": 62,
        "summary": "Average SEO, a few issues need attention.",
        "categories": [{
            "name": "Meta & Social",
            "score": 50,
            "checks": [{
                "name": "A very long check name that previously got cut off mid-word",
                "status": "Warning",
                "message": message,
                "value": "",
                "weight": 2,
                "category": "Meta & Social",
            }],
        }],
        "meta": {
            "checks_total": 1, "checks_passed": 0, "checks_warned": 1,
            "checks_failed": 0, "response_time_ms": 100,
        },
    }


def test_long_check_text_wraps_to_multiple_lines():
    # The fix: long names/messages wrap onto several lines instead of being cut.
    name_lines, msg_lines = pdf_report._wrap_check(
        {"name": "word " * 40, "message": "sentence " * 80}, 120, 300
    )
    assert len(name_lines) > 1
    assert len(msg_lines) > 1


def test_wrap_text_breaks_long_url_without_spaces():
    # A long URL has no spaces, so it must be broken by character to fit.
    url = "https://example.com/" + "a" * 300
    lines = pdf_report._wrap_text(url, "Helvetica", 9, 120)
    assert len(lines) > 1
    assert all(
        pdf_report.stringWidth(line, "Helvetica", 9) <= 120 for line in lines
    )


def test_report_shows_based_on_checks_date_and_score_meaning(tmp_path):
    out = tmp_path / "report.pdf"
    build_pdf(_sample_data("short message"), str(out))
    text, _ = _pdf_text_and_links(str(out))
    squished = text.replace(" ", "")
    # Same "Based on N checks" wording the screen shows.
    assert "Basedon1checks" in squished
    # The report date and what the score means are both present.
    assert date.today().isoformat() in text
    assert "70+" in squished and "poor" in text.lower()


def test_report_guides_are_relevant_and_clickable(tmp_path):
    out = tmp_path / "report.pdf"
    build_pdf(_sample_data("short message"), str(out))   # only Meta & Social has an issue
    text, links = _pdf_text_and_links(str(out))
    # The matching guide is present AND is a real clickable link (not just text).
    assert any("meta-tags-guide" in u for u in links)
    # Guides for categories without issues are not shown.
    assert "page-speed-guide" not in text
    assert "technical-seo-checklist" not in text


def test_build_pdf_wraps_long_text(tmp_path):
    out = tmp_path / "report.pdf"
    build_pdf(_sample_data("This is a very long check message. " * 15), str(out))
    assert out.exists()
    assert out.read_bytes()[:4] == b"%PDF"
    