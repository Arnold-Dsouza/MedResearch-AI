"""
Memory Bank - Long-term memory storage for agents.

Stores:
- Research history by topic
- User preferences
- Previous queries and results
- Domain knowledge
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import json
from pathlib import Path
import time


class MemoryBank:
    """
    Long-term memory storage for multi-agent system.
    
    Features:
    - Topic-based organization
    - Semantic search (future: vector embeddings)
    - User preference learning
    - Query result caching
    """
    
    def __init__(self, storage_path: str = "data/memory_bank"):
        """
        Initialize memory bank.
        
        Args:
            storage_path: Path to store memory data
        """
        # Use absolute path to avoid issues with working directory
        if not Path(storage_path).is_absolute():
            # Use env override or home directory if project path not writable
            env_base = Path.home() / "medresearch_ai" / "data" if not Path.cwd().exists() else Path.cwd() / "data"
            storage_path = env_base / "memory_bank"
        
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        self.topics: Dict[str, List[Dict[str, Any]]] = {}
        self.user_profiles: Dict[str, Dict[str, Any]] = {}
        self.query_cache: Dict[str, Dict[str, Any]] = {}
        
        self._load_memory()
    
    def store_research_result(
        self,
        topic: str,
        query: str,
        result: Dict[str, Any],
        tags: Optional[List[str]] = None
    ):
        """
        Store a research result for future reference.
        
        Args:
            topic: Main topic/condition
            query: Original query
            result: Research result to store
            tags: Optional tags for organization
        """
        if topic not in self.topics:
            self.topics[topic] = []
        
        entry = {
            "query": query,
            "result": result,
            "timestamp": datetime.now().isoformat(),
            "tags": tags or [],
            "access_count": 0
        }
        
        self.topics[topic].append(entry)
        self._persist_memory()
    
    def retrieve_by_topic(
        self,
        topic: str,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve stored results for a topic.
        
        Args:
            topic: Topic to search
            limit: Optional limit on results
            
        Returns:
            List of stored results
        """
        results = self.topics.get(topic, [])
        
        # Update access counts
        for result in results:
            result["access_count"] = result.get("access_count", 0) + 1
        
        self._persist_memory()
        
        # Sort by recency
        results.sort(key=lambda x: x["timestamp"], reverse=True)
        
        return results[:limit] if limit else results
    
    def search_similar_queries(
        self,
        query: str,
        threshold: float = 0.7
    ) -> List[Dict[str, Any]]:
        """
        Search for similar previous queries.
        
        Args:
            query: Query to match
            threshold: Similarity threshold (0-1)
            
        Returns:
            List of similar query results
        """
        # Simplified keyword matching
        # In production, use vector embeddings for semantic search
        query_lower = query.lower()
        query_words = set(query_lower.split())
        
        similar_results = []
        
        for topic, entries in self.topics.items():
            for entry in entries:
                entry_words = set(entry["query"].lower().split())
                
                # Calculate Jaccard similarity
                intersection = len(query_words & entry_words)
                union = len(query_words | entry_words)
                similarity = intersection / union if union > 0 else 0
                
                if similarity >= threshold:
                    similar_results.append({
                        **entry,
                        "topic": topic,
                        "similarity": similarity
                    })
        
        # Sort by similarity
        similar_results.sort(key=lambda x: x["similarity"], reverse=True)
        
        return similar_results
    
    def store_user_preference(
        self,
        user_id: str,
        preference_key: str,
        preference_value: Any
    ):
        """
        Store a user preference.
        
        Args:
            user_id: User identifier
            preference_key: Preference key
            preference_value: Preference value
        """
        if user_id not in self.user_profiles:
            self.user_profiles[user_id] = {
                "user_id": user_id,
                "preferences": {},
                "interests": [],
                "created_at": datetime.now().isoformat()
            }
        
        self.user_profiles[user_id]["preferences"][preference_key] = preference_value
        self._persist_memory()
    
    def get_user_preferences(
        self,
        user_id: str
    ) -> Dict[str, Any]:
        """
        Get all preferences for a user.
        
        Args:
            user_id: User identifier
            
        Returns:
            User preferences dictionary
        """
        return self.user_profiles.get(user_id, {}).get("preferences", {})
    
    def add_user_interest(
        self,
        user_id: str,
        topic: str
    ):
        """
        Track a user's interest in a topic.
        
        Args:
            user_id: User identifier
            topic: Topic of interest
        """
        if user_id not in self.user_profiles:
            self.store_user_preference(user_id, "initialized", True)
        
        interests = self.user_profiles[user_id].get("interests", [])
        if topic not in interests:
            interests.append(topic)
            self.user_profiles[user_id]["interests"] = interests
            self._persist_memory()
    
    def cache_query_result(
        self,
        query_hash: str,
        result: Dict[str, Any],
        ttl: int = 86400  # 24 hours default
    ):
        """
        Cache a query result for fast retrieval.
        
        Args:
            query_hash: Hash of the query
            result: Result to cache
            ttl: Time to live in seconds
        """
        self.query_cache[query_hash] = {
            "result": result,
            "cached_at": datetime.now().isoformat(),
            "ttl": ttl
        }
        self._persist_memory()
    
    def get_cached_result(
        self,
        query_hash: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get cached result if available and not expired.
        
        Args:
            query_hash: Hash of the query
            
        Returns:
            Cached result or None
        """
        cached = self.query_cache.get(query_hash)
        
        if not cached:
            return None
        
        # Check if expired
        cached_time = datetime.fromisoformat(cached["cached_at"])
        age = (datetime.now() - cached_time).total_seconds()
        
        if age > cached["ttl"]:
            del self.query_cache[query_hash]
            self._persist_memory()
            return None
        
        return cached["result"]
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get memory bank statistics."""
        total_topics = len(self.topics)
        total_entries = sum(len(entries) for entries in self.topics.values())
        total_users = len(self.user_profiles)
        cached_queries = len(self.query_cache)
        
        return {
            "topics": total_topics,
            "research_entries": total_entries,
            "users": total_users,
            "cached_queries": cached_queries,
            "top_topics": self._get_top_topics(5)
        }
    
    def _get_top_topics(self, limit: int = 5) -> List[Dict[str, Any]]:
        """Get most accessed topics."""
        topic_stats = []
        
        for topic, entries in self.topics.items():
            total_access = sum(e.get("access_count", 0) for e in entries)
            topic_stats.append({
                "topic": topic,
                "entries": len(entries),
                "total_accesses": total_access
            })
        
        topic_stats.sort(key=lambda x: x["total_accesses"], reverse=True)
        return topic_stats[:limit]
    
    def _persist_memory(self):
        """Persist memory to disk."""
        try:
            # Ensure directory exists with retries
            for attempt in range(3):
                try:
                    self.storage_path.mkdir(parents=True, exist_ok=True)
                    break
                except Exception:
                    if attempt == 2:
                        raise
                    time.sleep(0.1)

            files_to_write = {
                "topics.json": self.topics,
                "users.json": self.user_profiles,
                "cache.json": self.query_cache
            }
            for filename, payload in files_to_write.items():
                target = self.storage_path / filename
                for attempt in range(3):
                    try:
                        with open(target, "w") as f:
                            json.dump(payload, f, indent=2)
                        break
                    except FileNotFoundError as e:
                        if attempt == 2:
                            raise
                        print(f"[RETRY] Memory write {filename} attempt {attempt+1} failed ({e}); retrying...")
                        time.sleep(0.15)
                    except Exception:
                        raise
        except Exception as e:
            print(f"[ERROR] Failed to persist memory: {e}")
    
    def _load_memory(self):
        """Load memory from disk."""
        try:
            # Ensure directory exists
            self.storage_path.mkdir(parents=True, exist_ok=True)
            
            # Load topics
            topics_file = self.storage_path / "topics.json"
            if topics_file.exists():
                with open(topics_file, "r") as f:
                    self.topics = json.load(f)
            
            # Load users
            users_file = self.storage_path / "users.json"
            if users_file.exists():
                with open(users_file, "r") as f:
                    self.user_profiles = json.load(f)
            
            # Load cache
            cache_file = self.storage_path / "cache.json"
            if cache_file.exists():
                with open(cache_file, "r") as f:
                    self.query_cache = json.load(f)
        except Exception as e:
            print(f"[WARNING] Error loading memory: {e}")


# Global memory bank instance with writeability probe
def _is_writable(path: Path) -> bool:
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / "__writetest.tmp"
        with open(probe, "w") as f:
            f.write("ok")
        probe.unlink(missing_ok=True)
        return True
    except Exception:
        return False

project_memory_path = Path.cwd() / "data" / "memory_bank"
if _is_writable(project_memory_path):
    memory_bank = MemoryBank(storage_path=str(project_memory_path))
else:
    print("[INFO] Project path not writable; using fallback storage for memory bank")
    memory_bank = MemoryBank(storage_path=str(Path.home() / "medresearch_ai" / "data" / "memory_bank"))
