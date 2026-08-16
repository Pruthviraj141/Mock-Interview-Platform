SOURCE_RELIABILITY = {
    "official_site": 1.00,
    "official_jd": 0.98,
    "placement_cell": 0.90,
    "candidate_report": 0.85,
    "community_report": 0.80,   # Needs corroboration_count >= 2
    "forum": 0.60,
    "blog": 0.35,
}

def determine_source_type(url: str, company_name: str) -> str:
    """Heuristic to determine source type from URL."""
    url = url.lower()
    company_name = company_name.lower().replace(" ", "")
    
    if company_name in url and ("careers" in url or "jobs" in url):
        return "official_jd"
    if company_name in url:
        return "official_site"
    if ".edu" in url or "placement" in url:
        return "placement_cell"
    if "glassdoor" in url or "ambitionbox" in url or "leetcode.com/discuss/interview-experience" in url:
        return "candidate_report"
    if "reddit" in url or "quora" in url or "teamblind" in url or "leetcode.com/discuss" in url:
        return "forum"
    if "medium.com" in url or "blog" in url:
        return "blog"
    
    return "blog" # Default fallback

def compute_reliability_score(source_type: str, corroboration_count: int = 1) -> float:
    """Compute base reliability score."""
    # If it's a forum but corroborated by 2+ independent sources, upgrade to community_report
    if source_type == "forum" and corroboration_count >= 2:
        return SOURCE_RELIABILITY["community_report"]
        
    return SOURCE_RELIABILITY.get(source_type, 0.35)

def determine_provenance_tag(reliability_score: float, corroboration_count: int) -> str:
    """
    Given a claim's reliability_score and corroboration_count, compute its provenance tag deterministically.
    
    score >= 0.95                          -> Verified
    0.75 <= score < 0.95 and corroborated  -> Reported
    score < 0.75, or single uncorroborated
      source regardless of score           -> Inferred
    no qualifying evidence found           -> Unknown
    """
    
    # If score >= 0.95, it's Verified (regardless of corroboration, as it's official)
    if reliability_score >= 0.95:
        return "Verified"
        
    # If score is in [0.75, 0.95) AND corroborated (count >= 2) -> Reported
    if 0.75 <= reliability_score < 0.95 and corroboration_count >= 2:
        return "Reported"
        
    # Otherwise, Inferred (covers score < 0.75 OR uncorroborated in the [0.75, 0.95) range)
    return "Inferred"
