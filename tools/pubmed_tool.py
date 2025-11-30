"""
PubMed Tool - Custom tool for searching PubMed/NCBI databases.
PubMed Tool - Searches real PubMed database using BioPython Entrez.
"""

from typing import List, Dict, Any, Optional
import os

try:
    from Bio import Entrez
    ENTREZ_AVAILABLE = True
except ImportError:
    ENTREZ_AVAILABLE = False
    print("[WARNING] BioPython not installed. Using simulated results. Install with: pip install biopython")


class PubMedTool:
    """Tool for accessing real PubMed database."""
    
    def __init__(self, api_key: Optional[str] = None, email: str = None):
        self.api_key = api_key
        
        if ENTREZ_AVAILABLE:
            Entrez.email = email or os.getenv("NCBI_EMAIL", "research@medresearch.ai")
            if api_key:
                Entrez.api_key = api_key
        
        self.base_url = "https://pubmed.ncbi.nlm.nih.gov/"
    
    def search(self, query: str, max_results: int = 10, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Search PubMed for real papers."""
        if not ENTREZ_AVAILABLE:
            print("[INFO] Using simulated results (BioPython not installed)")
            return self._fallback_search(query, max_results, filters)
        
        try:
            filters = filters or {}
            date_from = filters.get("date_from", "2015")
            
            search_query = query
            if date_from:
                search_query += f" AND {date_from}:3000[dp]"
            
            study_types = filters.get("study_types", [])
            if study_types:
                type_filters = " OR ".join([f"{st}[pt]" for st in study_types])
                search_query += f" AND ({type_filters})"
            
            print(f"[INFO] Searching PubMed: {search_query}")
            
            handle = Entrez.esearch(db="pubmed", term=search_query, retmax=max_results, sort="relevance")
            record = Entrez.read(handle)
            handle.close()
            
            id_list = record["IdList"]
            
            if not id_list:
                print("[INFO] No results, using fallback")
                return self._fallback_search(query, max_results, filters)
            
            print(f"[INFO] Fetching {len(id_list)} papers...")
            
            handle = Entrez.efetch(db="pubmed", id=id_list, rettype="medline", retmode="xml")
            records = Entrez.read(handle)
            handle.close()
            
            papers = []
            for article_record in records['PubmedArticle']:
                paper = self._parse_article(article_record)
                if paper:
                    papers.append(paper)
            
            print(f"[SUCCESS] Retrieved {len(papers)} REAL papers from PubMed")
            return papers
            
        except Exception as e:
            print(f"[ERROR] PubMed API failed: {e}")
            return self._fallback_search(query, max_results, filters)
    
    def _parse_article(self, article_record: Dict) -> Optional[Dict[str, Any]]:
        """Parse PubMed article."""
        try:
            article = article_record['MedlineCitation']['Article']
            pmid = str(article_record['MedlineCitation']['PMID'])
            
            title = article.get('ArticleTitle', 'No title')
            
            authors = []
            if 'AuthorList' in article:
                for author in article['AuthorList'][:5]:
                    if 'LastName' in author and 'Initials' in author:
                        authors.append(f"{author['LastName']} {author['Initials']}")
                if len(article['AuthorList']) > 5:
                    authors.append("et al.")
            
            journal = article.get('Journal', {}).get('Title', 'Unknown')
            
            year = None
            if 'Journal' in article and 'JournalIssue' in article['Journal']:
                pub_date = article['Journal']['JournalIssue'].get('PubDate', {})
                year = pub_date.get('Year', None)
            
            abstract = ""
            if 'Abstract' in article and 'AbstractText' in article['Abstract']:
                abstract_parts = article['Abstract']['AbstractText']
                if isinstance(abstract_parts, list):
                    abstract = " ".join([str(part) for part in abstract_parts])
                else:
                    abstract = str(abstract_parts)
            
            doi = None
            if 'ELocationID' in article:
                for eloc in article['ELocationID']:
                    if eloc.attributes.get('EIdType') == 'doi':
                        doi = str(eloc)
            
            study_type = "Research Article"
            if 'PublicationTypeList' in article:
                pub_types = [str(pt) for pt in article['PublicationTypeList']]
                if any('Clinical Trial' in pt for pt in pub_types):
                    study_type = "Clinical Trial"
                elif any('Meta-Analysis' in pt for pt in pub_types):
                    study_type = "Meta-Analysis"
                elif any('Systematic Review' in pt for pt in pub_types):
                    study_type = "Systematic Review"
                elif any('Randomized Controlled Trial' in pt for pt in pub_types):
                    study_type = "RCT"
            
            return {
                "pmid": pmid,
                "title": title,
                "authors": authors,
                "journal": journal,
                "year": int(year) if year else None,
                "abstract": abstract if abstract else "No abstract",
                "doi": doi,
                "citations": None,
                "study_type": study_type,
                "url": f"{self.base_url}{pmid}/",
                "source": "PubMed (Real)"
            }
        except Exception as e:
            print(f"Parse error: {e}")
            return None
    
    def _fallback_search(self, query: str, max_results: int, filters: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Return empty list instead of simulated data (no fabrication)."""
        return []
    
    def get_paper_details(self, pmid: str) -> Optional[Dict[str, Any]]:
        """Get details for specific PMID."""
        if not ENTREZ_AVAILABLE:
            return None
        try:
            handle = Entrez.efetch(db="pubmed", id=pmid, rettype="medline", retmode="xml")
            records = Entrez.read(handle)
            handle.close()
            if records['PubmedArticle']:
                return self._parse_article(records['PubmedArticle'][0])
        except:
            pass
        return None


if __name__ == "__main__":
    tool = PubMedTool()
    results = tool.search("diabetes treatment", max_results=5)
    for i, p in enumerate(results, 1):
        print(f"{i}. {p['title']}\n   URL: {p['url']}\n")
