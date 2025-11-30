"""
Test suite for MedResearch AI agents
"""

import pytest
import asyncio
from agents.coordinator import CoordinatorAgent
from agents.synthesis_agent import SynthesisAgent
from agents.explanation_agent import ExplanationAgent
from tools.mcp_tools import EvidenceGrader, MedicalTermExtractor


class TestCoordinatorAgent:
    """Test Coordinator Agent functionality."""
    
    def test_coordinator_initialization(self):
        """Test that coordinator initializes correctly."""
        coordinator = CoordinatorAgent()
        assert coordinator.config.name == "CoordinatorAgent"
        assert coordinator.model is not None
    
    def test_query_parsing(self):
        """Test query parsing functionality."""
        coordinator = CoordinatorAgent()
        query = "What are treatments for diabetes?"
        
        parsed = coordinator.parse_query(query)
        
        assert "main_topic" in parsed
        assert "search_terms" in parsed
        assert "databases" in parsed
        assert len(parsed["search_terms"]) > 0


class TestMCPTools:
    """Test custom MCP tools."""
    
    def test_evidence_grader(self):
        """Test evidence grading tool."""
        grader = EvidenceGrader()
        
        result = grader.execute(
            study_type="RCT",
            sample_size=1000,
            peer_reviewed=True,
            conflicts=False
        )
        
        assert "grade" in result
        assert result["grade"] in ["A", "B", "C", "D"]
        assert "reasoning" in result
    
    def test_medical_term_extractor(self):
        """Test medical term extraction."""
        extractor = MedicalTermExtractor()
        
        text = "Type 2 diabetes is a chronic disease affecting blood sugar levels."
        result = extractor.execute(text)
        
        assert "conditions" in result
        assert "treatments" in result
        assert "anatomy" in result


class TestSynthesisAgent:
    """Test Synthesis Agent."""
    
    def test_synthesis_initialization(self):
        """Test synthesis agent initialization."""
        agent = SynthesisAgent()
        assert agent.config.name == "SynthesisAgent"
        assert agent.evidence_grader is not None
    
    def test_paper_analysis(self):
        """Test individual paper analysis."""
        agent = SynthesisAgent()
        
        papers = [
            {
                "title": "Test Paper on Diabetes",
                "authors": ["Smith A", "Jones B"],
                "journal": "Test Journal",
                "year": 2024,
                "abstract": "This study examines diabetes treatment options.",
                "study_type": "RCT",
                "doi": "10.1000/test"
            }
        ]
        
        result = agent.analyze_papers(papers)
        
        assert "papers" in result
        assert len(result["papers"]) == 1
        assert "evidence_grade" in result["papers"][0]


class TestExplanationAgent:
    """Test Explanation Agent."""
    
    def test_explanation_initialization(self):
        """Test explanation agent initialization."""
        agent = ExplanationAgent()
        assert agent.config.name == "ExplanationAgent"
    
    def test_brief_summary_generation(self):
        """Test brief summary generation."""
        agent = ExplanationAgent()
        
        synthesis_text = "Recent studies show that medication X is effective for condition Y."
        query = "What is the treatment for condition Y?"
        
        summary = agent._generate_brief_summary(synthesis_text, query)
        
        assert len(summary) > 0
        assert isinstance(summary, str)


@pytest.mark.asyncio
async def test_parallel_research():
    """Test parallel research agent execution."""
    from agents.research_agents import run_parallel_research
    
    search_terms = ["diabetes", "treatment"]
    results = await run_parallel_research(search_terms, max_results=5)
    
    assert "pubmed" in results
    assert "scholar" in results
    assert "clinical_trials" in results
    assert len(results["pubmed"]) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
