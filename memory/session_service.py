"""
Session Service - Manages agent sessions and state.

Implements InMemorySessionService pattern for:
- Session state persistence
- Conversation history
- Context management
- Multi-turn interactions
"""

from typing import Dict, Any, Optional, List
from datetime import datetime
import uuid
import json
import os
import time
from pathlib import Path


class InMemorySessionService:
    """
    In-memory session service for managing agent state.
    
    Features:
    - Create and manage sessions
    - Store conversation history
    - Persist context across interactions
    - Session timeout handling
    """
    
    def __init__(self, persist_path: Optional[str] = None):
        """
        Initialize session service.
        
        Args:
            persist_path: Optional path to persist sessions to disk
        """
        # Use absolute path to avoid issues with working directory
        if persist_path:
            path = Path(persist_path)
            if not path.is_absolute():
                path = Path.cwd() / path
            self.persist_path = path
        else:
            # Fallback to user home / temp if project directory not writable
            base_storage = os.getenv("MEDRESEARCH_STORAGE")
            if base_storage:
                self.persist_path = Path(base_storage) / "sessions"
            else:
                self.persist_path = Path.home() / "medresearch_ai" / "data" / "sessions"
        
        self.persist_path.mkdir(parents=True, exist_ok=True)
        
        self.sessions: Dict[str, Dict[str, Any]] = {}
        
        self._load_sessions()
    
    def create_session(
        self,
        user_id: str = "default",
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Create a new session.
        
        Args:
            user_id: User identifier
            metadata: Optional session metadata
            
        Returns:
            Session ID
        """
        session_id = str(uuid.uuid4())
        
        self.sessions[session_id] = {
            "session_id": session_id,
            "user_id": user_id,
            "created_at": datetime.now().isoformat(),
            "last_accessed": datetime.now().isoformat(),
            "conversation_history": [],
            "context": {},
            "metadata": metadata or {}
        }
        
        self._persist_session(session_id)
        return session_id
    
    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Get session by ID.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Session dictionary or None if not found
        """
        session = self.sessions.get(session_id)
        if session:
            session["last_accessed"] = datetime.now().isoformat()
            # Don't persist on every get - only on updates
        return session
    
    def update_session(
        self,
        session_id: str,
        update: Dict[str, Any]
    ) -> bool:
        """
        Update session data.
        
        Args:
            session_id: Session identifier
            update: Dictionary with updates
            
        Returns:
            True if successful, False otherwise
        """
        if session_id not in self.sessions:
            return False
        
        self.sessions[session_id].update(update)
        self.sessions[session_id]["last_accessed"] = datetime.now().isoformat()
        self._persist_session(session_id)
        return True
    
    def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Add a message to conversation history.
        
        Args:
            session_id: Session identifier
            role: Message role (user/assistant/system)
            content: Message content
            metadata: Optional message metadata
            
        Returns:
            True if successful
        """
        session = self.get_session(session_id)
        if not session:
            return False
        
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        }
        
        session["conversation_history"].append(message)
        self._persist_session(session_id)
        return True
    
    def get_conversation_history(
        self,
        session_id: str,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Get conversation history for a session.
        
        Args:
            session_id: Session identifier
            limit: Optional limit on number of messages
            
        Returns:
            List of conversation messages
        """
        session = self.get_session(session_id)
        if not session:
            return []
        
        history = session["conversation_history"]
        return history[-limit:] if limit else history
    
    def set_context(
        self,
        session_id: str,
        key: str,
        value: Any
    ) -> bool:
        """
        Set a context value for the session.
        
        Args:
            session_id: Session identifier
            key: Context key
            value: Context value
            
        Returns:
            True if successful
        """
        session = self.get_session(session_id)
        if not session:
            return False
        
        session["context"][key] = value
        self._persist_session(session_id)
        return True
    
    def get_context(
        self,
        session_id: str,
        key: Optional[str] = None
    ) -> Any:
        """
        Get context value(s) from session.
        
        Args:
            session_id: Session identifier
            key: Optional specific key to retrieve
            
        Returns:
            Context value or entire context dict
        """
        session = self.get_session(session_id)
        if not session:
            return None
        
        if key:
            return session["context"].get(key)
        return session["context"]
    
    def delete_session(self, session_id: str) -> bool:
        """
        Delete a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if successful
        """
        if session_id in self.sessions:
            del self.sessions[session_id]
            
            # Delete persisted file
            if self.persist_path:
                try:
                    session_file = self.persist_path / f"{session_id}.json"
                    if session_file.exists():
                        session_file.unlink()
                except Exception as e:
                    print(f"[WARNING] Failed to delete session file {session_id}: {e}")
            
            return True
        return False
    
    def list_sessions(self, user_id: Optional[str] = None) -> List[str]:
        """
        List all session IDs, optionally filtered by user.
        
        Args:
            user_id: Optional user ID filter
            
        Returns:
            List of session IDs
        """
        if user_id:
            return [
                sid for sid, session in self.sessions.items()
                if session["user_id"] == user_id
            ]
        return list(self.sessions.keys())
    
    def _persist_session(self, session_id: str):
        """Persist session to disk if path is configured."""
        if self.persist_path and session_id in self.sessions:
            try:
                # Ensure directory exists before writing (retry attempts)
                for attempt in range(3):
                    try:
                        self.persist_path.mkdir(parents=True, exist_ok=True)
                        break
                    except Exception as e:
                        if attempt == 2:
                            raise
                        time.sleep(0.1)

                session_file = self.persist_path / f"{session_id}.json"

                if not self.persist_path.exists():
                    print(f"[DIAG] Persist path missing before write: {self.persist_path}")
                    self.persist_path.mkdir(parents=True, exist_ok=True)

                for attempt in range(3):
                    try:
                        with open(session_file, "w") as f:
                            json.dump(self.sessions[session_id], f, indent=2)
                        break
                    except FileNotFoundError as e:
                        if attempt == 2:
                            raise
                        print(f"[RETRY] Session write attempt {attempt+1} failed ({e}); retrying...")
                        time.sleep(0.15)
                    except Exception:
                        raise
            except Exception as e:
                print(f"[ERROR] Failed to persist session {session_id}: {e}")
    
    def _load_sessions(self):
        """Load sessions from disk."""
        if not self.persist_path:
            return
        
        # Create directory if it doesn't exist
        self.persist_path.mkdir(parents=True, exist_ok=True)
        
        # Only load if directory exists and has files
        if not self.persist_path.exists():
            return
        
        for session_file in self.persist_path.glob("*.json"):
            try:
                if session_file.exists() and session_file.is_file():
                    with open(session_file, "r") as f:
                        session = json.load(f)
                        self.sessions[session["session_id"]] = session
            except Exception as e:
                print(f"[WARNING] Error loading session {session_file}: {e}")
    
    def _get_session_file(self, session_id):
        session_file = self.persist_path / f"{session_id}.json"
        print(f"[DEBUG] Session file path: {session_file.resolve()}")  # Debug print
        return session_file


# Global session service instance
# Try project path first; if writes fail later code will still use fallback logic if re-instantiated
project_default = Path.cwd() / "data" / "sessions"

def _is_writable(test_path: Path) -> bool:
    try:
        test_path.mkdir(parents=True, exist_ok=True)
        probe = test_path / "__writetest.tmp"
        with open(probe, "w") as f:
            f.write("ok")
        probe.unlink(missing_ok=True)
        return True
    except Exception:
        return False

if _is_writable(project_default):
    session_service = InMemorySessionService(persist_path=str(project_default))
else:
    # Use fallback by omitting persist_path (will select home directory)
    print(f"[INFO] Project path not writable; using fallback storage for sessions")
    session_service = InMemorySessionService(persist_path=None)
