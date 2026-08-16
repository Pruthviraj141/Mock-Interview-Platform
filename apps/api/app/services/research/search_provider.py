import logging
import asyncio
from typing import List, Dict
from duckduckgo_search import DDGS
from bs4 import BeautifulSoup
import httpx

logger = logging.getLogger(__name__)

class SearchProvider:
    """Interface for search providers."""
    async def query(self, company: str, role: str, topic_seeds: List[str]) -> List[Dict[str, str]]:
        raise NotImplementedError

class DuckDuckGoSearchProvider(SearchProvider):
    async def query(self, company: str, role: str, topic_seeds: List[str]) -> List[Dict[str, str]]:
        results = []
        try:
            # We use synchronous DDGS in a thread or asyncio.to_thread since DDGS handles async weirdly sometimes,
            # but DDGS has an AsyncDDGS. Let's use AsyncDDGS if available, or just run it via to_thread
            def sync_search():
                collected = []
                with DDGS() as ddgs:
                    for seed in topic_seeds:
                        q = f"{company} {role} {seed}"
                        logger.info(f"Querying DDG for: {q}")
                        # Fetch top 3 results per seed
                        res = ddgs.text(q, max_results=3)
                        for r in res:
                            collected.append({
                                "url": r["href"],
                                "title": r["title"],
                                "snippet": r["body"]
                            })
                return collected
                
            results = await asyncio.to_thread(sync_search)
            
            # Deduplicate by URL
            unique_results = {}
            for r in results:
                if r["url"] not in unique_results:
                    unique_results[r["url"]] = r
                    
            return list(unique_results.values())
        except Exception as e:
            logger.error(f"Error querying DuckDuckGo: {e}")
            return []

async def fetch_and_clean_page(url: str) -> str:
    """Fetches a URL and extracts clean text using BeautifulSoup."""
    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=10.0) as client:
            # Set a common user agent to avoid being blocked trivially
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"}
            response = await client.get(url, headers=headers)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Remove scripts, styles, and other non-text elements
            for element in soup(["script", "style", "nav", "footer", "header", "noscript"]):
                element.decompose()
                
            text = soup.get_text(separator=' ')
            # Clean up whitespace
            import re
            clean_text = re.sub(r'\s+', ' ', text).strip()
            
            # Truncate to reasonable length to avoid overwhelming LLMs (e.g. max 15k chars)
            return clean_text[:15000]
            
    except Exception as e:
        logger.warning(f"Failed to fetch or parse {url}: {e}")
        return ""
