"""
Metrics tracking for agent performance and evaluation.

Tracks:
- Agent execution time
- Number of papers processed
- API calls and costs
- Success/failure rates
- Quality scores
"""

from typing import Dict, Any, List
from datetime import datetime
import json
from pathlib import Path
import time


class MetricsTracker:
    """Track and store metrics for agent evaluation."""
    
    def __init__(self):
        """Initialize metrics tracker."""
        self.metrics = {
            "sessions": [],
            "total_queries": 0,
            "total_papers_analyzed": 0,
            "total_execution_time": 0.0,
            "agent_calls": {}
        }
        self.current_session = None
    
    def start_session(self, session_id: str, query: str):
        """Start a new metrics tracking session."""
        self.current_session = {
            "session_id": session_id,
            "query": query,
            "start_time": datetime.now().isoformat(),
            "agent_timings": {},
            "papers_found": 0,
            "papers_analyzed": 0,
            "api_calls": 0
        }
    
    def record_agent_timing(self, agent_name: str, duration: float):
        """Record execution time for an agent."""
        if self.current_session:
            self.current_session["agent_timings"][agent_name] = duration
            
        if agent_name not in self.metrics["agent_calls"]:
            self.metrics["agent_calls"][agent_name] = 0
        self.metrics["agent_calls"][agent_name] += 1
    
    def record_papers(self, found: int, analyzed: int):
        """Record number of papers found and analyzed."""
        if self.current_session:
            self.current_session["papers_found"] = found
            self.current_session["papers_analyzed"] = analyzed
            self.metrics["total_papers_analyzed"] += analyzed
    
    def end_session(self):
        """End the current session and save metrics."""
        if self.current_session:
            self.current_session["end_time"] = datetime.now().isoformat()
            
            # Calculate total session time
            start = datetime.fromisoformat(self.current_session["start_time"])
            end = datetime.fromisoformat(self.current_session["end_time"])
            duration = (end - start).total_seconds()
            
            self.current_session["total_duration"] = duration
            self.metrics["total_execution_time"] += duration
            self.metrics["total_queries"] += 1
            
            # Save session
            self.metrics["sessions"].append(self.current_session)
            self.current_session = None
            
            # Persist to disk
            self.save_metrics()
    
    def save_metrics(self):
        """Save metrics to JSON file."""
        try:
            preferred = Path.cwd() / "logs"
            fallback = Path.home() / "medresearch_ai" / "logs"

            def _is_writable(p: Path) -> bool:
                try:
                    p.mkdir(parents=True, exist_ok=True)
                    probe = p / "__writetest.tmp"
                    with open(probe, "w") as f:
                        f.write("ok")
                    probe.unlink(missing_ok=True)
                    return True
                except Exception:
                    return False

            metrics_dir = preferred if _is_writable(preferred) else fallback
            if metrics_dir == fallback:
                print("[INFO] Using fallback metrics directory (project path not writable)")

            for attempt in range(3):
                try:
                    metrics_dir.mkdir(parents=True, exist_ok=True)
                    break
                except Exception:
                    if attempt == 2:
                        raise
                    time.sleep(0.1)
            metrics_file = metrics_dir / "metrics.json"
            for attempt in range(3):
                try:
                    with open(metrics_file, "w") as f:
                        json.dump(self.metrics, f, indent=2)
                    break
                except FileNotFoundError as e:
                    if attempt == 2:
                        raise
                    print(f"[RETRY] Metrics write attempt {attempt+1} failed ({e}); retrying...")
                    time.sleep(0.15)
                except Exception:
                    raise
        except Exception as e:
            print(f"[WARNING] Failed to save metrics: {e}")
    
    def get_summary(self) -> Dict[str, Any]:
        """Get summary of all metrics."""
        return {
            "total_queries": self.metrics["total_queries"],
            "total_papers_analyzed": self.metrics["total_papers_analyzed"],
            "average_execution_time": (
                self.metrics["total_execution_time"] / self.metrics["total_queries"]
                if self.metrics["total_queries"] > 0
                else 0
            ),
            "agent_calls": self.metrics["agent_calls"],
            "recent_sessions": self.metrics["sessions"][-5:]  # Last 5 sessions
        }


# Global metrics tracker instance
metrics_tracker = MetricsTracker()
