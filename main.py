"""
Main entry point for MedResearch AI agent system.

Orchestrates the complete workflow:
1. Initialize all agents
2. Create session
3. Execute research workflow
4. Return results
"""

import asyncio
from typing import Dict, Any
import time
from datetime import datetime

from agents.coordinator import CoordinatorAgent
from agents.research_agents import run_parallel_research
from agents.synthesis_agent import SynthesisAgent
from agents.explanation_agent import ExplanationAgent
from memory.session_service import session_service
from memory.memory_bank import memory_bank
from observability.logger import get_logger
from observability.metrics import metrics_tracker

logger = get_logger("Main")


class MedResearchAI:
    """
    Main orchestrator for the Medical Research AI system.
    
    Coordinates all agents and manages the complete workflow.
    """
    
    def __init__(self):
        """Initialize the multi-agent system."""
        logger.info("Initializing MedResearch AI system")
        
        # Initialize agents
        self.coordinator = CoordinatorAgent()
        self.synthesis_agent = SynthesisAgent()
        self.explanation_agent = ExplanationAgent()
        
        logger.info("All agents initialized successfully")
    
    async def process_query(
        self,
        query: str,
        session_id: str = None,
        user_id: str = "default"
    ) -> Dict[str, Any]:
        """
        Process a medical research query through the full agent pipeline.
        
        Args:
            query: User's medical research question
            session_id: Optional existing session ID
            user_id: User identifier
            
        Returns:
            Complete research results with synthesis and explanation
        """
        logger.info(f"Processing query: {query}")
        start_time = time.time()
        
        # Start metrics tracking
        if not session_id:
            session_id = session_service.create_session(user_id=user_id)
        metrics_tracker.start_session(session_id, query)
        
        try:
            # Step 1: Coordinator parses query and creates plan
            logger.info("Step 1: Coordinator parsing query")
            coord_start = time.time()
            
            parsed_result = self.coordinator.parse_query(query)
            research_plan = self.coordinator.create_research_plan(parsed_result)
            
            coord_time = time.time() - coord_start
            metrics_tracker.record_agent_timing("CoordinatorAgent", coord_time)
            
            # Store in session
            session_service.set_context(session_id, "research_plan", research_plan)
            session_service.add_message(session_id, "user", query)
            
            # Step 2: Run parallel research agents
            logger.info("Step 2: Running parallel research agents")
            research_start = time.time()
            
            search_terms = parsed_result.get("search_terms", [query])
            research_results = await run_parallel_research(
                search_terms=search_terms,
                max_results=25
            )
            
            research_time = time.time() - research_start
            metrics_tracker.record_agent_timing("ResearchAgents", research_time)
            
            # Combine all papers (literature + pubmed only as 'papers')
            all_papers = []
            paper_sources = ["pubmed", "literature"]
            for source, papers in research_results.items():
                if source in paper_sources:
                    all_papers.extend(papers)

            # Filter out any entries without a valid URL or that look simulated
            filtered_papers = []
            for p in all_papers:
                url = p.get("url")
                title = p.get("title", "")
                source = p.get("source", "")
                if not url or not url.startswith("http"):
                    continue
                if "SIMULATED" in title.upper() or "Simulated" in source:
                    continue
                filtered_papers.append(p)

            logger.info(f"Retrieved {len(all_papers)} raw papers; {len(filtered_papers)} after filtering real-only")
            metrics_tracker.record_papers(len(filtered_papers), len(filtered_papers))
            
            # Step 3: Synthesis agent analyzes papers
            logger.info("Step 3: Synthesis agent analyzing papers")
            synthesis_start = time.time()
            
            synthesis_result = self.synthesis_agent.synthesize(
                papers=all_papers,
                original_query=query
            )
            
            synthesis_time = time.time() - synthesis_start
            metrics_tracker.record_agent_timing("SynthesisAgent", synthesis_time)
            
            # Step 4: Explanation agent creates patient-friendly version
            logger.info("Step 4: Explanation agent generating patient materials")
            explanation_start = time.time()
            
            explanation_result = self.explanation_agent.generate_patient_explanation(
                synthesis=synthesis_result,
                target_audience="general"
            )
            
            explanation_time = time.time() - explanation_start
            metrics_tracker.record_agent_timing("ExplanationAgent", explanation_time)
            
            # Combine results
            complete_result = {
                "session_id": session_id,
                "query": query,
                "timestamp": datetime.now().isoformat(),
                "parsed_query": parsed_result,
                "research_results": {
                    "papers": filtered_papers,
                    "sources": list(research_results.keys()),
                    "total_papers": len(filtered_papers),
                    "trials": research_results.get("clinical_trials", [])
                },
                "synthesis": synthesis_result,
                "explanation": explanation_result,
                "execution_time": {
                    "total": time.time() - start_time,
                    "coordinator": coord_time,
                    "research": research_time,
                    "synthesis": synthesis_time,
                    "explanation": explanation_time
                },
                "metrics": {
                    "papers_analyzed": len(filtered_papers),
                    "evidence_quality": explanation_result["evidence_quality"]
                }
            }
            
            # Store in session and memory bank
            session_service.add_message(
                session_id,
                "assistant",
                explanation_result["brief_summary"],
                {"full_result": complete_result}
            )
            
            # Store in memory bank for future reference
            main_topic = parsed_result.get("main_topic", "general")
            memory_bank.store_research_result(
                topic=main_topic,
                query=query,
                result=complete_result,
                tags=parsed_result.get("search_terms", [])
            )
            
            # Track user interest
            memory_bank.add_user_interest(user_id, main_topic)
            
            # End metrics tracking
            metrics_tracker.end_session()
            
            logger.info(f"Query processed successfully in {complete_result['execution_time']['total']:.2f}s")
            
            return complete_result
            
        except Exception as e:
            logger.error(f"Error processing query: {e}")
            metrics_tracker.end_session()
            
            return {
                "session_id": session_id,
                "query": query,
                "error": str(e),
                "status": "failed"
            }


async def main():
    """Main function for CLI usage."""
    
    print("=" * 60)
    print("MedResearch AI - Medical Literature Research Assistant")
    print("=" * 60)
    print()
    
    # Initialize system
    system = MedResearchAI()
    
    # Example query
    query = "What are the latest treatment guidelines for Type 2 Diabetes?"
    
    print(f"Query: {query}")
    print("\nProcessing... (this may take a few moments)\n")
    
    # Process query
    result = await system.process_query(query)
    
    # Display results
    if "error" not in result:
        print("=" * 60)
        print("BRIEF SUMMARY")
        print("=" * 60)
        print(result["explanation"]["brief_summary"])
        print()
        
        print("=" * 60)
        print("EXECUTION METRICS")
        print("=" * 60)
        print(f"Total Time: {result['execution_time']['total']:.2f}s")
        print(f"Papers Analyzed: {result['metrics']['papers_analyzed']}")
        print(f"Evidence Quality: {result['metrics']['evidence_quality']}")
        print()
        
        print("=" * 60)
        print("For detailed results, use the Streamlit UI:")
        print("  streamlit run app.py")
        print("=" * 60)
    else:
        print(f"Error: {result['error']}")


if __name__ == "__main__":
    asyncio.run(main())
