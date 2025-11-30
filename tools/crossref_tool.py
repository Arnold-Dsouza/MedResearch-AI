"""CrossRef Tool - fetches scholarly article metadata via CrossRef API.

API Docs: https://api.crossref.org/swagger-ui/index.html
"""
from typing import List, Dict, Any
import requests

BASE_URL = "https://api.crossref.org/works"

class CrossRefTool:
    def __init__(self, timeout: int = 12):
        self.timeout = timeout

    def search(self, query: str, max_results: int = 10, from_year: int = 2018) -> List[Dict[str, Any]]:
        params = {
            "query": query,
            "rows": max_results,
            "filter": f"from-pub-date:{from_year}-01-01"
        }
        try:
            r = requests.get(BASE_URL, params=params, timeout=self.timeout)
            r.raise_for_status()
            data = r.json()
            items = data.get("message", {}).get("items", [])
            papers = []
            for item in items:
                title_list = item.get("title") or []
                title = title_list[0] if title_list else "No title"
                authors_raw = item.get("author") or []
                authors = []
                for a in authors_raw[:8]:
                    given = a.get("given", "")
                    family = a.get("family", "")
                    full = f"{family} {given}".strip()
                    if full:
                        authors.append(full)
                doi = item.get("DOI")
                url = item.get("URL") or (f"https://doi.org/{doi}" if doi else None)
                if not url:
                    continue
                journal = None
                if item.get("container-title"):
                    journal = item.get("container-title")[0]
                year = None
                if item.get("issued") and item["issued"].get("date-parts"):
                    year = item["issued"]["date-parts"][0][0]
                abstract = item.get("abstract") or "No abstract"
                study_type = item.get("type", "article")
                papers.append({
                    "title": title,
                    "authors": authors or ["Unknown"],
                    "year": year,
                    "journal": journal,
                    "abstract": abstract,
                    "doi": doi,
                    "citations": None,
                    "study_type": study_type,
                    "url": url,
                    "source": "CrossRef"
                })
            return papers
        except Exception:
            return []

if __name__ == "__main__":
    tool = CrossRefTool()
    results = tool.search("diabetes treatment", max_results=3)
    for i, p in enumerate(results, 1):
        print(f"{i}. {p['title']}\n   URL: {p['url']}")
