"""
Test memory and session management
"""

import pytest
from memory.session_service import InMemorySessionService
from memory.memory_bank import MemoryBank
import tempfile
import shutil


class TestSessionService:
    """Test session service functionality."""
    
    def setup_method(self):
        """Set up test session service."""
        self.temp_dir = tempfile.mkdtemp()
        self.service = InMemorySessionService(persist_path=self.temp_dir)
    
    def teardown_method(self):
        """Clean up after tests."""
        shutil.rmtree(self.temp_dir)
    
    def test_create_session(self):
        """Test session creation."""
        session_id = self.service.create_session(user_id="test_user")
        
        assert session_id is not None
        assert len(session_id) > 0
        
        session = self.service.get_session(session_id)
        assert session is not None
        assert session["user_id"] == "test_user"
    
    def test_add_message(self):
        """Test adding messages to session."""
        session_id = self.service.create_session()
        
        success = self.service.add_message(
            session_id,
            role="user",
            content="Test message"
        )
        
        assert success
        
        history = self.service.get_conversation_history(session_id)
        assert len(history) == 1
        assert history[0]["role"] == "user"
        assert history[0]["content"] == "Test message"
    
    def test_context_management(self):
        """Test context storage and retrieval."""
        session_id = self.service.create_session()
        
        self.service.set_context(session_id, "test_key", "test_value")
        
        value = self.service.get_context(session_id, "test_key")
        assert value == "test_value"


class TestMemoryBank:
    """Test memory bank functionality."""
    
    def setup_method(self):
        """Set up test memory bank."""
        self.temp_dir = tempfile.mkdtemp()
        self.memory = MemoryBank(storage_path=self.temp_dir)
    
    def teardown_method(self):
        """Clean up after tests."""
        shutil.rmtree(self.temp_dir)
    
    def test_store_research_result(self):
        """Test storing research results."""
        self.memory.store_research_result(
            topic="diabetes",
            query="diabetes treatments",
            result={"test": "data"},
            tags=["diabetes", "treatment"]
        )
        
        results = self.memory.retrieve_by_topic("diabetes")
        assert len(results) == 1
        assert results[0]["query"] == "diabetes treatments"
    
    def test_similar_query_search(self):
        """Test similar query search."""
        # Store some results
        self.memory.store_research_result(
            topic="diabetes",
            query="diabetes type 2 treatment",
            result={"test": "data1"}
        )
        
        self.memory.store_research_result(
            topic="diabetes",
            query="managing diabetes with medication",
            result={"test": "data2"}
        )
        
        # Search for similar
        similar = self.memory.search_similar_queries(
            "diabetes treatment options",
            threshold=0.3
        )
        
        assert len(similar) >= 1
    
    def test_user_preferences(self):
        """Test user preference storage."""
        self.memory.store_user_preference(
            user_id="test_user",
            preference_key="language",
            preference_value="simple"
        )
        
        prefs = self.memory.get_user_preferences("test_user")
        assert prefs["language"] == "simple"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
