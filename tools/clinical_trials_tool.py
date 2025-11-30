"""ClinicalTrials.gov Tool - retrieves real trial metadata via public API.

API Docs: https://clinicaltrials.gov/api/gui/ref/api_urls
"""
from typing import List, Dict, Any
import requests

BASE_URL = "https://clinicaltrials.gov/api/query/study_fields"
FIELDS = [
    "NCTId","BriefTitle","Condition","StudyType","Phase","OverallStatus","EnrollmentCount","StartDate"
]

class ClinicalTrialsTool:
    def __init__(self, timeout: int = 12):
        self.timeout = timeout

    def search(self, query: str, max_results: int = 10) -> List[Dict[str, Any]]:
        params = {
            "expr": query,
            "fields": ",".join(FIELDS),
            "min_rnk": 1,
            "max_rnk": max_results,
            "fmt": "json"
        }
        try:
            r = requests.get(BASE_URL, params=params, timeout=self.timeout)
            r.raise_for_status()
            data = r.json()
            studies = data.get("StudyFieldsResponse", {}).get("StudyFields", [])
            trials = []
            for s in studies:
                def first(field):
                    return field[0] if field else None
                trial = {
                    "title": first(s.get("BriefTitle")) or "No title",
                    "nct_id": first(s.get("NCTId")),
                    "status": first(s.get("OverallStatus")),
                    "phase": first(s.get("Phase")),
                    "condition": first(s.get("Condition")),
                    "study_type": first(s.get("StudyType")),
                    "enrollment": first(s.get("EnrollmentCount")),
                    "start_date": first(s.get("StartDate")),
                    "url": f"https://clinicaltrials.gov/study/{first(s.get('NCTId'))}" if first(s.get("NCTId")) else None,
                    "source": "ClinicalTrials.gov"
                }
                if trial["url"]:
                    trials.append(trial)
            return trials
        except Exception:
            return []

if __name__ == "__main__":
    tool = ClinicalTrialsTool()
    results = tool.search("diabetes", max_results=3)
    for i, t in enumerate(results, 1):
        print(f"{i}. {t['title']}\n   URL: {t['url']}")
