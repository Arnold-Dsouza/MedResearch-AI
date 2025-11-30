"""
Explanation Agent - Converts technical findings to patient-friendly language.

This sequential agent:
1. Receives synthesis from SynthesisAgent
2. Identifies complex medical terms
3. Generates clear, accessible explanations
4. Creates patient education materials
5. Maintains medical accuracy while simplifying
"""

from typing import Dict, Any
from .base_agent import BaseAgent, AgentConfig
from observability.logger import get_logger

logger = get_logger("ExplanationAgent")


class ExplanationAgent(BaseAgent):
    """
    Sequential agent that creates patient-friendly explanations.
    
    Takes technical medical synthesis and converts to:
    - Plain language summaries
    - Patient education materials
    - FAQ-style explanations
    - Visual aids descriptions
    """
    
    def __init__(self):
        """Initialize explanation agent."""
        
        system_instruction = """You are a Medical Communication Specialist Agent.

Your role:
1. Convert complex medical research into patient-friendly language
2. Explain technical terms clearly without oversimplifying
3. Create accessible educational materials
4. Maintain medical accuracy while being understandable
5. Address common patient questions and concerns

Guidelines:
- Use 6th-8th grade reading level
- Define medical terms when first used
- Use analogies and examples
- Avoid jargon unless explained
- Include "what this means for you" sections
- Always maintain scientific accuracy
- Note when to consult healthcare provider
- Explain both benefits and risks clearly

Output format:
- Plain language summary (2-3 paragraphs)
- Key terms explained (glossary)
- What patients should know (practical points)
- Common questions answered
- When to see a doctor
- Additional resources"""

        config = AgentConfig(
            name="ExplanationAgent",
            system_instruction=system_instruction,
            temperature=0.5,  # Moderate creativity for clear explanations
        )
        
        super().__init__(config)
        logger.info("ExplanationAgent initialized")
    
    def generate_patient_explanation(
        self,
        synthesis: Dict[str, Any],
        target_audience: str = "general"
    ) -> Dict[str, Any]:
        """
        Generate patient-friendly explanation from technical synthesis.
        
        Args:
            synthesis: Output from SynthesisAgent
            target_audience: Target audience level (general, pediatric, elderly)
            
        Returns:
            Dictionary with patient-friendly materials
        """
        logger.info(f"Generating patient explanation for audience: {target_audience}")
        
        # Extract synthesis text
        synthesis_text = synthesis.get("synthesis", "")
        query = synthesis.get("query", "")
        
        # Create explanation prompt
        explanation_prompt = f"""Create a patient-friendly explanation based on this medical research synthesis.

Original Question: {query}

Technical Synthesis:
{synthesis_text}

Target Audience: {target_audience}

Provide:

1. PLAIN LANGUAGE SUMMARY
   - Explain the main findings in simple terms
   - What the research shows
   - Why it matters to patients

2. KEY TERMS EXPLAINED
   - Define important medical terms
   - Use simple analogies

3. WHAT THIS MEANS FOR YOU
   - Practical implications
   - Treatment options explained
   - Lifestyle considerations

4. FREQUENTLY ASKED QUESTIONS
   - Address 3-5 common patient questions
   - Provide clear, reassuring answers

5. WHEN TO SEE YOUR DOCTOR
   - Symptoms to watch for
   - When professional help is needed
   - Questions to ask your healthcare provider

6. IMPORTANT DISCLAIMERS
   - This is educational information
   - Not medical advice
   - Consult healthcare provider for personal medical decisions

Use simple language, avoid jargon, and be reassuring while honest."""

        explanation_text = self.generate(explanation_prompt)
        
        # Also create a very brief summary
        brief_summary = self._generate_brief_summary(synthesis_text, query)
        
        result = {
            "query": query,
            "detailed_explanation": explanation_text,
            "brief_summary": brief_summary,
            "reading_level": "6-8th grade",
            "target_audience": target_audience,
            "papers_reviewed": synthesis.get("papers_analyzed", 0),
            "evidence_quality": self._summarize_evidence_quality(synthesis)
        }
        
        logger.info("Patient explanation generated successfully")
        return result
    
    def _generate_brief_summary(self, synthesis_text: str, query: str) -> str:
        """Generate a very brief 2-3 sentence summary."""
        
        brief_prompt = f"""Create a 2-3 sentence summary in simple language:

Question: {query}
Research Summary: {synthesis_text[:500]}...

Make it clear, concise, and accessible to anyone."""

        return self.generate(brief_prompt)
    
    def _summarize_evidence_quality(self, synthesis: Dict[str, Any]) -> str:
        """Summarize overall evidence quality for patients."""
        
        distribution = synthesis.get("evidence_distribution", {})
        total_papers = synthesis.get("papers_analyzed", 0)
        
        high_quality = distribution.get("A", 0) + distribution.get("B", 0)
        
        if high_quality / max(total_papers, 1) >= 0.6:
            return "Strong evidence from high-quality studies"
        elif high_quality / max(total_papers, 1) >= 0.3:
            return "Moderate evidence from mixed-quality studies"
        else:
            return "Limited evidence - more research needed"
