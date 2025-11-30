"""
Research Agents - Parallel agents that search different medical databases.

Includes:
- PubMedResearchAgent: Searches PubMed/NCBI databases
- ScholarResearchAgent: Searches Google Scholar
- ClinicalTrialsAgent: Searches clinical trials databases

Each agent runs in parallel to maximize speed and coverage.
"""

from typing import List, Dict, Any
from .base_agent import BaseAgent, AgentConfig, AgentResponse
from tools.pubmed_tool import PubMedTool
from tools.semantic_scholar_tool import SemanticScholarTool
from tools.crossref_tool import CrossRefTool
from tools.clinical_trials_tool import ClinicalTrialsTool
from observability.logger import get_logger
import asyncio

logger = get_logger("ResearchAgents")


class PubMedResearchAgent(BaseAgent):
    """
    Specialized agent for searching PubMed medical literature.
    
    Uses custom MCP tool to access PubMed API and retrieve relevant papers.
    """
    
    def __init__(self):
        """Initialize PubMed research agent."""
        
        system_instruction = """You are a PubMed Research Specialist Agent.

Your role:
1. Search PubMed database for medical literature
2. Filter results by relevance, quality, and recency
3. Extract key information: title, authors, abstract, publication date, citations
4. Assess paper quality and evidence level
5. Return structured results with metadata

Guidelines:
- Prioritize recent publications (last 5 years)
- Focus on peer-reviewed journals
- Identify study type (RCT, meta-analysis, case study, etc.)
- Extract key findings and conclusions
- Note limitations and conflicts of interest"""

        config = AgentConfig(
            name="PubMedResearchAgent",
            system_instruction=system_instruction,
            temperature=0.2,  # Low temperature for factual retrieval
        )
        
        super().__init__(config)
        self.pubmed_tool = PubMedTool()
        logger.info("PubMedResearchAgent initialized")
    
    async def search_async(
        self,
        search_terms: List[str],
        max_results: int = 10,
        filters: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        """
        Asynchronously search PubMed for relevant papers.
        
        Args:
            search_terms: List of search terms
            max_results: Maximum number of results to return
            filters: Optional filters (date range, study type, etc.)
            
        Returns:
            List of paper metadata dictionaries
        """
        logger.info(f"Searching PubMed with terms: {search_terms}")
        
        try:
            # Use PubMed tool to search (async simulation)
            results = await asyncio.to_thread(
                self.pubmed_tool.search,
                query=" AND ".join(search_terms),
                max_results=max_results,
                filters=filters
            )
            
            # Papers already include metadata; skip AI analysis to avoid quota issues
            logger.info(f"Retrieved {len(results)} papers from PubMed")
            return results
            
        except Exception as e:
            logger.error(f"PubMed search failed: {e}")
            return []


class LiteratureResearchAgent(BaseAgent):
    """Aggregates real scholarly literature from Semantic Scholar + CrossRef (no fabrication)."""

    def __init__(self):
        system_instruction = """You aggregate real scholarly publications from open metadata sources.
Return only records with resolvable URLs (DOI or canonical). Do not fabricate content."""
        config = AgentConfig(
            name="LiteratureResearchAgent",
            system_instruction=system_instruction,
            temperature=0.2,
        )
        super().__init__(config)
        self.semantic_tool = SemanticScholarTool()
        self.crossref_tool = CrossRefTool()
        logger.info("LiteratureResearchAgent initialized")

    async def search_async(
        self,
        search_terms: List[str],
        max_results: int = 10,
        filters: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        logger.info(f"Searching literature sources with terms: {search_terms}")
        query = " ".join(search_terms)[:300]
        # Run both tools in threads
        semantic_results = await asyncio.to_thread(self.semantic_tool.search, query=query, max_results=max_results)
        crossref_results = await asyncio.to_thread(self.crossref_tool.search, query=query, max_results=max_results)
        combined = semantic_results + crossref_results
        # Deduplicate by DOI or title
        seen = set()
        deduped = []
        for p in combined:
            key = p.get("doi") or p.get("title")
            if key and key not in seen:
                seen.add(key)
                deduped.append(p)
            if len(deduped) >= max_results:
                break
        logger.info(f"Retrieved {len(deduped)} real literature records")
        return deduped


class ClinicalTrialsAgent(BaseAgent):
    """Real clinical trials retrieval via ClinicalTrials.gov API."""

    def __init__(self):
        system_instruction = """You retrieve real clinical trials; return only actual registry entries."""
        config = AgentConfig(name="ClinicalTrialsAgent", system_instruction=system_instruction, temperature=0.2)
        super().__init__(config)
        self.ct_tool = ClinicalTrialsTool()
        logger.info("ClinicalTrialsAgent initialized (real)")

    async def search_async(
        self,
        search_terms: List[str],
        max_results: int = 10,
        filters: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        logger.info(f"Searching ClinicalTrials.gov with terms: {search_terms}")
        query = " ".join(search_terms)[:300]
        trials = await asyncio.to_thread(self.ct_tool.search, query=query, max_results=max_results)
        logger.info(f"Retrieved {len(trials)} real trials")
        return trials


async def run_parallel_research(
    search_terms: List[str],
    max_results: int = 10,
    filters: Dict[str, Any] = None
) -> Dict[str, List[Dict[str, Any]]]:
    """
    Run all research agents in parallel for maximum speed.
    
    Args:
        search_terms: Search terms for all agents
        max_results: Max results per agent
        filters: Optional filters
        
    Returns:
        Dictionary with results from each agent
    """
    logger.info("Starting parallel research across all agents")
    
    # Initialize all agents
    pubmed_agent = PubMedResearchAgent()
    literature_agent = LiteratureResearchAgent()
    trials_agent = ClinicalTrialsAgent()
    
    # Run all searches in parallel using asyncio
    pubmed_task = pubmed_agent.search_async(search_terms, max_results, filters)
    literature_task = literature_agent.search_async(search_terms, max_results, filters)
    trials_task = trials_agent.search_async(search_terms, max_results, filters)
    
    # Gather results
    pubmed_results, literature_results, trials_results = await asyncio.gather(
        pubmed_task,
        literature_task,
        trials_task
    )
    
    results = {
        "pubmed": pubmed_results,
        "literature": literature_results,
        "clinical_trials": trials_results
    }
    
    total_papers = sum(len(r) for r in results.values())
    logger.info(f"Parallel research complete. Total papers: {total_papers}")
    
    return results
