"""Semantic Scholar Tool - retrieves real papers via Semantic Scholar API.

API docs: https://api.semanticscholar.org/api-docs/graph
"""
from typing import List, Dict, Any
import requests

BASE_URL = "https://api.semanticscholar.org/graph/v1/paper/search"

class SemanticScholarTool:
    def __init__(self, timeout: int = 12):
        self.timeout = timeout

    def search(self, query: str, max_results: int = 10) -> List[Dict[str, Any]]:
        params = {
            "query": query,
            "limit": max_results,
            "fields": "title,year,authors,url,abstract,venue,publicationTypes,externalIds,openAccessPdf"
        }
        try:
            r = requests.get(BASE_URL, params=params, timeout=self.timeout)
            r.raise_for_status()
            data = r.json()
            papers = []
            for item in data.get("data", []):
                # Build author list
                authors = [a.get("name") for a in item.get("authors", []) if a.get("name")]
                doi = None
                ext_ids = item.get("externalIds") or {}
                if isinstance(ext_ids, dict):
                    doi = ext_ids.get("DOI")
                url = item.get("url") or (f"https://doi.org/{doi}" if doi else None)
                if not url:
                    continue  # skip entries without a resolvable URL
                papers.append({
                    "title": item.get("title", "No title"),
                    "authors": authors or ["Unknown"],
                    "year": item.get("year"),
                    "journal": item.get("venue"),
                    "abstract": item.get("abstract") or "No abstract",
                    "doi": doi,
                    "citations": None,  # Not in this endpoint
                    "study_type": (", ".join(item.get("publicationTypes", [])) or "Research Article"),
                    "url": url,
                    "source": "Semantic Scholar"
                })
            return papers
        except Exception:
            return []

if __name__ == "__main__":
    tool = SemanticScholarTool()
    results = tool.search("diabetes treatment", max_results=3)
    for i, p in enumerate(results, 1):
        print(f"{i}. {p['title']}\n   URL: {p['url']}")
