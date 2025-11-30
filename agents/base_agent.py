"""
Configuration and utilities for Gemini-powered agents using ADK principles.

This module provides the foundation for creating LLM-powered agents with:
- Gemini API integration
- Conversation history management
- Tool calling support
- Error handling and retries
"""

import os
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

# Configure Gemini
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)


@dataclass
class AgentConfig:
    """Configuration for an AI agent."""
    name: str
    model: str = "gemini-2.5-flash"  # Latest stable Gemini model
    temperature: float = 0.7
    max_tokens: int = 8192
    system_instruction: str = ""
    enable_tools: bool = True


class BaseAgent:
    """
    Base class for all agents in the multi-agent system.
    
    Provides:
    - Gemini model initialization
    - Conversation management
    - Tool execution framework
    - Observability hooks
    """
    
    def __init__(self, config: AgentConfig):
        """
        Initialize the base agent.
        
        Args:
            config: Agent configuration including model settings
        """
        self.config = config
        self.conversation_history = []
        
        # Initialize Gemini model with system instruction
        generation_config = {
            "temperature": config.temperature,
            "max_output_tokens": config.max_tokens,
        }
        
        self.model = genai.GenerativeModel(
            model_name=config.model,
            generation_config=generation_config,
            system_instruction=config.system_instruction
        )
        
        # Start chat session for conversation continuity
        self.chat = self.model.start_chat(history=[])
    
    def generate(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> str:
        """
        Generate a response using the Gemini model.
        
        Args:
            prompt: User prompt or query
            context: Optional context dictionary for additional information
            
        Returns:
            Generated response text
        """
        try:
            # Add context to prompt if provided
            if context:
                enhanced_prompt = f"Context: {context}\n\nQuery: {prompt}"
            else:
                enhanced_prompt = prompt
            
            # Generate response using chat session (maintains history)
            response = self.chat.send_message(enhanced_prompt)
            
            # Store in conversation history
            self.conversation_history.append({
                "role": "user",
                "content": prompt
            })
            self.conversation_history.append({
                "role": "assistant", 
                "content": response.text
            })
            
            return response.text
            
        except Exception as e:
            error_msg = f"Error in {self.config.name}: {str(e)}"
            print(error_msg)
            return f"I encountered an error: {error_msg}"
    
    def reset_conversation(self):
        """Reset the conversation history."""
        self.conversation_history = []
        self.chat = self.model.start_chat(history=[])


class AgentResponse:
    """Standardized response format for agents."""
    
    def __init__(
        self,
        agent_name: str,
        content: str,
        confidence: float = 1.0,
        sources: List[str] = None,
        metadata: Dict[str, Any] = None
    ):
        """
        Create an agent response.
        
        Args:
            agent_name: Name of the agent that generated the response
            content: The response content
            confidence: Confidence score (0-1)
            sources: List of source citations
            metadata: Additional metadata
        """
        self.agent_name = agent_name
        self.content = content
        self.confidence = confidence
        self.sources = sources or []
        self.metadata = metadata or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert response to dictionary format."""
        return {
            "agent": self.agent_name,
            "content": self.content,
            "confidence": self.confidence,
            "sources": self.sources,
            "metadata": self.metadata
        }
