import pytest
from app.services.research.scoring import compute_reliability_score, determine_provenance_tag, SOURCE_RELIABILITY

def test_single_uncorroborated_forum():
    score = compute_reliability_score("forum", 1)
    assert score == SOURCE_RELIABILITY["forum"]
    
    tag = determine_provenance_tag(score, 1)
    assert tag == "Inferred"

def test_corroborated_forum():
    score = compute_reliability_score("forum", 2)
    # Should upgrade to community_report
    assert score == SOURCE_RELIABILITY["community_report"]
    
    tag = determine_provenance_tag(score, 2)
    assert tag == "Reported"

def test_official_site():
    score = compute_reliability_score("official_site", 1)
    assert score == 1.00
    
    tag = determine_provenance_tag(score, 1)
    assert tag == "Verified"
    
def test_candidate_report_uncorroborated():
    score = compute_reliability_score("candidate_report", 1)
    assert score == 0.85
    
    # Needs corroboration to be "Reported", else "Inferred"
    tag = determine_provenance_tag(score, 1)
    assert tag == "Inferred"

def test_candidate_report_corroborated():
    score = compute_reliability_score("candidate_report", 3)
    assert score == 0.85
    
    tag = determine_provenance_tag(score, 3)
    assert tag == "Reported"

def test_blog():
    score = compute_reliability_score("blog", 5)
    assert score == 0.35
    
    tag = determine_provenance_tag(score, 5)
    # Even if highly corroborated, score < 0.75 means Inferred
    assert tag == "Inferred"
