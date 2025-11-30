"""
Synthesis Agent - Analyzes and synthesizes research papers.

This sequential agent:
1. Receives papers from research agents
2. Analyzes each paper for key findings
3. Identifies patterns and consensus
4. Detects contradictions and controversies
5. Grades evidence quality
6. Produces comprehensive synthesis
"""

from typing import List, Dict, Any
from .base_agent import BaseAgent, AgentConfig
from tools.mcp_tools import get_tool
from observability.logger import get_logger

logger = get_logger("SynthesisAgent")


class SynthesisAgent(BaseAgent):
    """
    Sequential agent that synthesizes findings from multiple papers.
    
    Uses:
    - Evidence grading tool
    - Medical term extraction
    - Pattern recognition via LLM
    """
    
    def __init__(self):
        """Initialize synthesis agent."""
        
        system_instruction = """You are a Medical Research Synthesis Specialist Agent.

Your role:
1. Analyze multiple research papers on the same topic
2. Extract key findings from each paper
3. Identify consensus views vs. controversial points
4. Detect patterns and trends in the research
5. Grade evidence quality using standardized criteria
6. Synthesize findings into coherent summary

Guidelines:
- Focus on clinical relevance and practical applications
- Note strength of evidence for each claim
- Identify gaps in research
- Highlight most recent and high-quality studies
- Flag contradictory findings and explain why
- Use evidence-based medicine principles

Output format:
- Executive summary (2-3 paragraphs)
- Key findings (bulleted list with evidence grades)
- Consensus vs. controversy sections
- Clinical implications
- Research gaps and future directions
- All claims must cite specific papers"""

        config = AgentConfig(
            name="SynthesisAgent",
            system_instruction=system_instruction,
            temperature=0.4,  # Moderate creativity for synthesis
        )
        
        super().__init__(config)
        
        # Load MCP tools
        self.evidence_grader = get_tool("evidence_grader")
        self.term_extractor = get_tool("medical_term_extractor")
        self.citation_formatter = get_tool("citation_formatter")
        
        logger.info("SynthesisAgent initialized")
    
    def analyze_papers(self, papers: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze collection of papers and extract key information.
        
        Args:
            papers: List of paper dictionaries from research agents
            
        Returns:
            Analysis with key findings, evidence grades, and patterns
        """
        logger.info(f"Analyzing {len(papers)} papers")
        
        analyzed_papers = []
        
        for paper in papers:
            # Grade evidence quality
            evidence_grade = self.evidence_grader.execute(
                study_type=paper.get("study_type", "unknown"),
                sample_size=paper.get("sample_size", 0),
                peer_reviewed=True,
                conflicts=paper.get("conflicts_of_interest", False)
            )
            
            # Extract medical terms
            terms = self.term_extractor.execute(
                text=paper.get("abstract", "") + " " + paper.get("title", "")
            )
            
            # Format citation
            citation = self.citation_formatter.execute(
                authors=paper.get("authors", []),
                title=paper.get("title", ""),
                journal=paper.get("journal", ""),
                year=paper.get("year", 2024),
                doi=paper.get("doi", "")
            )
            
            analyzed_papers.append({
                "original": paper,
                "evidence_grade": evidence_grade,
                "medical_terms": terms,
                "citation": citation
            })
        
        logger.info(f"Completed individual paper analysis")
        return {
            "papers": analyzed_papers,
            "total_papers": len(analyzed_papers)
        }
    
    def synthesize(
        self,
        papers: List[Dict[str, Any]],
        original_query: str
    ) -> Dict[str, Any]:
        """
        Synthesize findings from multiple papers into coherent summary.
        
        Args:
            papers: List of analyzed papers
            original_query: Original research question
            
        Returns:
            Comprehensive synthesis with executive summary, findings, and implications
        """
        logger.info(f"Synthesizing {len(papers)} papers for query: {original_query}")
        
        # First, analyze individual papers
        analysis = self.analyze_papers(papers)
        analyzed_papers = analysis["papers"]
        
        # Create synthesis prompt with paper summaries
        papers_summary = []
        for i, analyzed in enumerate(analyzed_papers, 1):
            paper = analyzed["original"]
            grade = analyzed["evidence_grade"]["grade"]
            
            papers_summary.append(
                f"Paper {i} (Grade {grade}):\n"
                f"Title: {paper.get('title', 'N/A')}\n"
                f"Study Type: {paper.get('study_type', 'N/A')}\n"
                f"Key Points: {paper.get('abstract', 'N/A')[:300]}...\n"
                f"Citation: {analyzed['citation']}\n"
            )
        
        synthesis_prompt = f"""Synthesize these research papers to answer: "{original_query}"

Papers to analyze:
{''.join(papers_summary)}

Provide a comprehensive synthesis including:

1. EXECUTIVE SUMMARY (2-3 paragraphs)
   - Main findings across all papers
   - Overall strength of evidence
   - Clinical relevance

2. KEY FINDINGS (with evidence grades)
   - List major findings with supporting papers
   - Include evidence grade (A/B/C/D) for each
   - Note consensus vs. individual findings

3. CONSENSUS VS. CONTROVERSY
   - Areas of scientific agreement
   - Contradictory findings and explanations
   - Uncertainty and limitations

4. CLINICAL IMPLICATIONS
   - Practical applications
   - Treatment recommendations
   - Patient counseling points

5. RESEARCH GAPS
   - What remains unknown
   - Future research directions

Format each section clearly and cite specific papers."""

        synthesis_text = self.generate(synthesis_prompt)
        
        result = {
            "query": original_query,
            "synthesis": synthesis_text,
            "papers_analyzed": len(papers),
            "evidence_distribution": self._calculate_evidence_distribution(analyzed_papers),
            "analyzed_papers": analyzed_papers
        }
        
        logger.info("Synthesis completed successfully")
        return result
    
    def _calculate_evidence_distribution(
        self,
        analyzed_papers: List[Dict[str, Any]]
    ) -> Dict[str, int]:
        """Calculate distribution of evidence grades."""
        distribution = {"A": 0, "B": 0, "C": 0, "D": 0}
        
        for analyzed in analyzed_papers:
            grade = analyzed["evidence_grade"]["grade"]
            distribution[grade] = distribution.get(grade, 0) + 1
        
        return distribution
