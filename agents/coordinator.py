"""
Coordinator Agent - Orchestrates the multi-agent research workflow.

This agent:
1. Receives user queries
2. Breaks down complex research questions
3. Delegates to specialized agents (Research, Synthesis, Explanation)
4. Manages workflow state and session
5. Aggregates results from multiple agents
"""

from typing import Dict, Any, List
from .base_agent import BaseAgent, AgentConfig, AgentResponse
from observability.logger import get_logger

logger = get_logger("CoordinatorAgent")


class CoordinatorAgent(BaseAgent):
    """
    Main orchestration agent that manages the research workflow.
    
    Workflow:
    1. Parse user query and identify research intent
    2. Initiate parallel research agents for different databases
    3. Collect results and pass to synthesis agent
    4. Generate patient-friendly explanation
    5. Return comprehensive results with sources
    """
    
    def __init__(self):
        """Initialize the coordinator agent with specialized system instructions."""
        
        system_instruction = """You are a Medical Research Coordinator Agent.

Your role:
1. Analyze medical research queries and break them into searchable components
2. Identify key topics, conditions, treatments, or research areas
3. Coordinate multiple research agents to gather comprehensive information
4. Ensure quality control and validate medical claims
5. Maintain conversation context and session state

Guidelines:
- Extract specific medical terms, conditions, and treatments from queries
- Identify the type of information needed (treatments, diagnostics, guidelines, etc.)
- Prioritize evidence-based, peer-reviewed sources
- Flag controversial or uncertain findings
- Always maintain scientific accuracy

Output format:
- Research plan with specific search terms for each database
- Priority levels for different information types
- Quality criteria for paper selection"""

        config = AgentConfig(
            name="CoordinatorAgent",
            system_instruction=system_instruction,
            temperature=0.3,  # Lower temperature for consistent planning
        )
        
        super().__init__(config)
        logger.info("CoordinatorAgent initialized")
    
    def parse_query(self, query: str) -> Dict[str, Any]:
        """
        Parse user query into structured research parameters.
        
        Args:
            query: User's medical research question
            
        Returns:
            Dictionary containing:
            - search_terms: List of terms to search
            - research_type: Type of research needed
            - databases: Which databases to query
            - filters: Any specific filters (date, study type, etc.)
        """
        logger.info(f"Parsing query: {query}")
        
        # Use Gemini to extract structured information from query
        parsing_prompt = f"""Analyze this medical research query and extract:
1. Main medical condition or topic
2. Specific search terms for database queries
3. Type of information needed (treatment, diagnosis, prevention, etc.)
4. Suggested databases (PubMed, Clinical Trials, Google Scholar)
5. Any date or quality filters

Query: {query}

Provide output in this JSON format:
{{
    "main_topic": "...",
    "search_terms": ["term1", "term2", "..."],
    "research_type": "...",
    "databases": ["PubMed", "..."],
    "filters": {{"date_from": "2020", "study_types": ["RCT", "Meta-analysis"]}}
}}"""

        response = self.generate(parsing_prompt)
        
        # Parse the JSON response (in production, add error handling)
        try:
            import json
            # Extract JSON from response (Gemini sometimes adds markdown)
            response_clean = response.strip()
            if "```json" in response_clean:
                response_clean = response_clean.split("```json")[1].split("```")[0]
            elif "```" in response_clean:
                response_clean = response_clean.split("```")[1].split("```")[0]
            
            parsed = json.loads(response_clean.strip())
            logger.info(f"Query parsed successfully: {parsed}")
            return parsed
        except Exception as e:
            logger.error(f"Failed to parse query response: {e}")
            # Fallback to basic parsing
            return {
                "main_topic": query,
                "search_terms": [query],
                "research_type": "general",
                "databases": ["PubMed", "Google Scholar"],
                "filters": {}
            }
    
    def create_research_plan(self, parsed_query: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a detailed research plan for parallel agents.
        
        Args:
            parsed_query: Structured query information
            
        Returns:
            Research plan with specific tasks for each agent
        """
        logger.info("Creating research plan")
        
        plan = {
            "parallel_tasks": [],
            "sequential_tasks": [],
            "quality_criteria": {
                "min_year": parsed_query.get("filters", {}).get("date_from", 2015),
                "preferred_study_types": ["RCT", "Meta-analysis", "Systematic Review"],
                "min_citations": 10
            }
        }
        
        # Create tasks for each database
        for database in parsed_query.get("databases", ["PubMed"]):
            plan["parallel_tasks"].append({
                "agent": f"{database}ResearchAgent",
                "database": database,
                "search_terms": parsed_query["search_terms"],
                "max_results": 10
            })
        
        # Sequential tasks
        plan["sequential_tasks"] = [
            {"agent": "SynthesisAgent", "task": "analyze_and_synthesize"},
            {"agent": "ExplanationAgent", "task": "generate_patient_explanation"}
        ]
        
        logger.info(f"Research plan created with {len(plan['parallel_tasks'])} parallel tasks")
        return plan
    
    def orchestrate(
        self,
        query: str,
        session_context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Main orchestration method - coordinates entire research workflow.
        
        Args:
            query: User's medical research question
            session_context: Optional session context from previous queries
            
        Returns:
            Complete research results with sources and explanations
        """
        logger.info(f"Starting orchestration for query: {query}")
        
        try:
            # Step 1: Parse query
            parsed_query = self.parse_query(query)
            
            # Step 2: Create research plan
            research_plan = self.create_research_plan(parsed_query)
            
            # Step 3: Execute plan (placeholder - actual implementation in main.py)
            # This would trigger parallel research agents, then synthesis, then explanation
            
            result = {
                "status": "plan_created",
                "query": query,
                "parsed_query": parsed_query,
                "research_plan": research_plan,
                "message": "Research plan created successfully. Execute with research agents."
            }
            
            logger.info("Orchestration plan created successfully")
            return result
            
        except Exception as e:
            logger.error(f"Orchestration failed: {e}")
            return {
                "status": "error",
                "error": str(e),
                "query": query
            }
