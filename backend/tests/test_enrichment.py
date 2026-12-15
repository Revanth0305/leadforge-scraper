from app.enrichment.crawler import extract_contacts_from_html
from app.enrichment.validator import compute_lead_score, deduplicate_leads
from app.models import RawDiscoveryLead


def test_extract_contacts_filters_junk_and_keeps_valid_emails():
    html = """
    <html>
      <head>
        <title>Acme Solar Co</title>
        <meta name="description" content="Commercial solar panels in Austin." />
      </head>
      <body>
        <img src="logo@2x.png" />
        <a href="mailto:sales@acmesolar.com?subject=Quote">Email Us</a>
        <a href="tel:+15125550199">Call</a>
        <a href="/contact">Contact</a>
        <a href="https://linkedin.com/company/acme-solar">LinkedIn</a>
        <p>Reach support at info@example.com or hello@acmesolar.com.</p>
      </body>
    </html>
    """
    result = extract_contacts_from_html(html, base_url="https://acmesolar.com")
    assert "sales@acmesolar.com" in result["emails"]
    assert "hello@acmesolar.com" in result["emails"]
    assert all("example.com" not in e and not e.endswith(".png") for e in result["emails"])
    assert "+15125550199" in result["phones"]
    assert result["social_links"]["linkedin"] == "https://linkedin.com/company/acme-solar"
    assert "https://acmesolar.com/contact" in result["contact_links"]
    assert result["summary"] == "Commercial solar panels in Austin."


def test_deduplicate_leads_merges_by_domain():
    leads = [
        RawDiscoveryLead(
            business_name="Acme Solar",
            website="https://www.acmesolar.com",
            emails=["sales@acmesolar.com"],
            phones=[],
            provider="demo",
        ),
        RawDiscoveryLead(
            business_name="Acme Solar LLC",
            website="https://acmesolar.com/home",
            emails=["info@acmesolar.com"],
            phones=["+1 512-555-0199"],
            provider="demo",
        ),
    ]
    merged = deduplicate_leads(leads)
    assert len(merged) == 1
    assert set(merged[0].emails) == {"sales@acmesolar.com", "info@acmesolar.com"}
    assert merged[0].phones == ["+1 512-555-0199"]


def test_compute_lead_score():
    high = compute_lead_score(
        primary_email="sales@acme.com",
        email_status="verified_mx",
        primary_phone="+1 512-555-0199",
        website="https://acme.com",
        rating=4.8,
        social_links={"linkedin": "https://linkedin.com/company/acme"},
    )
    low = compute_lead_score("", "none", "", "", None, {})
    assert high == 100
    assert low == 0
