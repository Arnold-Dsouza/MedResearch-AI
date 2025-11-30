"""
Streamlit UI for MedResearch AI

Provides an interactive web interface for:
- Submitting research queries
- Viewing results with visualizations
- Managing sessions
- Exploring memory bank
- Monitoring metrics
"""

import streamlit as st
import asyncio
from datetime import datetime
import json
from pathlib import Path

from main import MedResearchAI
from memory.session_service import session_service
from memory.memory_bank import memory_bank
from observability.metrics import metrics_tracker


# Ensure all required directories exist
def setup_directories():
    """Create all required directories at startup."""
    base_path = Path.cwd()
    directories = [
        base_path / "data" / "sessions",
        base_path / "data" / "memory_bank",
        base_path / "logs"
    ]
    for dir_path in directories:
        dir_path.mkdir(parents=True, exist_ok=True)
        print(f"[SETUP] Created directory: {dir_path}")

# Run setup
setup_directories()


# Page configuration
st.set_page_config(
    page_title="MedResearch AI",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)


# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .paper-card {
        background-color: #ffffff;
        border-left: 4px solid #1f77b4;
        padding: 1rem;
        margin: 0.5rem 0;
        border-radius: 0.3rem;
    }
</style>
""", unsafe_allow_html=True)


# Initialize session state
if 'system' not in st.session_state:
    st.session_state.system = MedResearchAI()
if 'current_session' not in st.session_state:
    st.session_state.current_session = None
if 'results' not in st.session_state:
    st.session_state.results = None


def main():
    """Main Streamlit application."""
    
    # Header
    st.markdown('<h1 class="main-header">🏥 MedResearch AI</h1>', unsafe_allow_html=True)
    st.markdown(
        '<p style="text-align: center; color: #666;">Medical Literature Research Assistant - Powered by Multi-Agent AI</p>',
        unsafe_allow_html=True
    )
    st.markdown("---")
    
    # Sidebar
    with st.sidebar:
        st.header("📊 System Status")
        
        # Session info
        if st.session_state.current_session:
            session = session_service.get_session(st.session_state.current_session)
            if session:
                st.success(f"✅ Active Session")
                st.caption(f"ID: {st.session_state.current_session[:8]}...")
        else:
            st.info("💤 No active session")
        
        st.markdown("---")
        
        # Memory bank stats
        st.header("🧠 Memory Bank")
        stats = memory_bank.get_statistics()
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Topics", stats["topics"])
            st.metric("Research Entries", stats["research_entries"])
        with col2:
            st.metric("Users", stats["users"])
            st.metric("Cached Queries", stats["cached_queries"])
        
        # Top topics
        if stats["top_topics"]:
            st.subheader("📈 Top Topics")
            for topic_stat in stats["top_topics"][:3]:
                st.caption(f"• {topic_stat['topic']} ({topic_stat['entries']} entries)")
        
        st.markdown("---")
        
        # Metrics
        st.header("📈 Performance Metrics")
        metrics_summary = metrics_tracker.get_summary()
        
        if metrics_summary["total_queries"] > 0:
            st.metric("Total Queries", metrics_summary["total_queries"])
            st.metric("Papers Analyzed", metrics_summary["total_papers_analyzed"])
            st.metric(
                "Avg. Time (s)",
                f"{metrics_summary['average_execution_time']:.1f}"
            )
        else:
            st.info("No queries processed yet")
    
    # Main content area
    tab1, tab2, tab3 = st.tabs(["🔍 Research Query", "📚 Results", "💾 History"])
    
    with tab1:
        render_query_tab()
    
    with tab2:
        render_results_tab()
    
    with tab3:
        render_history_tab()


def render_query_tab():
    """Render the research query tab."""
    
    st.header("Submit Research Query")
    st.markdown("Ask a medical research question and get comprehensive, evidence-based answers.")
    
    # Query input
    query = st.text_area(
        "Research Question",
        placeholder="Example: What are the latest treatment guidelines for Type 2 Diabetes?",
        height=100,
        key="query_input"
    )
    
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        submit_button = st.button("🚀 Start Research", type="primary", use_container_width=True)
    
    with col2:
        if st.button("🔄 New Session", use_container_width=True):
            st.session_state.current_session = session_service.create_session()
            st.success("New session created!")
            st.rerun()
    
    with col3:
        if st.button("🗑️ Clear Results", use_container_width=True):
            st.session_state.results = None
            st.rerun()
    
    # Process query
    if submit_button and query.strip():
        with st.spinner("🔬 Processing your query... This may take a few moments."):
            
            # Progress indicators
            progress_container = st.container()
            with progress_container:
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                # Simulate progress (in production, use actual agent callbacks)
                status_text.text("📋 Step 1/4: Coordinator analyzing query...")
                progress_bar.progress(25)
                
                status_text.text("🔍 Step 2/4: Research agents searching databases...")
                progress_bar.progress(50)
                
                status_text.text("🧪 Step 3/4: Synthesis agent analyzing papers...")
                progress_bar.progress(75)
                
                # Run async query processing
                try:
                    result = asyncio.run(
                        st.session_state.system.process_query(
                            query=query,
                            session_id=st.session_state.current_session
                        )
                    )
                    
                    status_text.text("✍️ Step 4/4: Generating patient-friendly explanation...")
                    progress_bar.progress(100)
                    
                    # Store results
                    st.session_state.results = result
                    st.session_state.current_session = result["session_id"]
                    
                    progress_container.empty()
                    st.success("✅ Research complete! View results in the Results tab.")
                    st.balloons()
                    
                except Exception as e:
                    st.error(f"❌ Error processing query: {str(e)}")
                    progress_container.empty()
    
    elif submit_button:
        st.warning("⚠️ Please enter a research question.")


def render_results_tab():
    """Render the results display tab."""
    
    if not st.session_state.results:
        st.info("💡 Submit a research query in the 'Research Query' tab to see results here.")
        return
    
    result = st.session_state.results
    
    # Header with query
    st.header("Research Results")
    st.markdown(f"**Query:** _{result['query']}_")
    if 'timestamp' in result:
        st.caption(f"Completed at: {result['timestamp']}")
    st.markdown("---")
    
    # Quick summary metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "📊 Papers Analyzed",
            result["metrics"]["papers_analyzed"]
        )
    
    with col2:
        st.metric(
            "⏱️ Total Time",
            f"{result['execution_time']['total']:.1f}s"
        )
    
    with col3:
        st.metric(
            "🎯 Evidence Quality",
            result["metrics"]["evidence_quality"]
        )
    
    with col4:
        sources = len(result["research_results"]["sources"])
        st.metric("🔍 Sources", sources)
    
    st.markdown("---")
    
    # Patient-friendly explanation
    st.subheader("📝 Patient-Friendly Summary")
    
    explanation = result["explanation"]
    
    # Brief summary
    st.markdown("### Quick Summary")
    st.info(explanation["brief_summary"])
    
    # Detailed explanation (expandable)
    with st.expander("📖 Detailed Explanation", expanded=True):
        st.markdown(explanation["detailed_explanation"])
    
    st.markdown("---")
    
    # Technical synthesis
    st.subheader("🔬 Technical Synthesis")
    
    synthesis = result["synthesis"]
    
    with st.expander("📊 Full Synthesis Report", expanded=False):
        st.markdown(synthesis["synthesis"])
    
    # Evidence distribution chart
    st.markdown("### Evidence Quality Distribution")
    
    evidence_dist = synthesis.get("evidence_distribution", {})
    
    if evidence_dist:
        import pandas as pd
        
        df = pd.DataFrame([
            {"Grade": grade, "Count": count}
            for grade, count in evidence_dist.items()
        ])
        
        st.bar_chart(df.set_index("Grade"))
    
    # Individual papers
    st.markdown("---")
    st.subheader("📚 Analyzed Papers")
    
    papers = result["research_results"]["papers"]
    trials = result["research_results"].get("trials", [])
    source_list = result["research_results"]["sources"]

    st.info(f"Real Papers: {len(papers)} | Trials: {len(trials)} | Sources queried: {', '.join(source_list)}")

    if not papers:
        st.warning("No real papers found for this query (sources queried returned none). Try refining your terms or broadening date range.")
    else:
        for i, paper in enumerate(papers, 1):
            with st.expander(f"Paper {i}: {paper.get('title', 'No title')}", expanded=False):
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.markdown(f"**Authors:** {', '.join(paper.get('authors', ['Unknown']))}")
                    st.markdown(f"**Journal:** {paper.get('journal', 'N/A')}")
                    st.markdown(f"**Abstract:** {paper.get('abstract', 'No abstract')[:450]}...")
                with col2:
                    st.metric("Year", paper.get("year", "N/A"))
                    st.caption(f"**Source:** {paper.get('source', 'N/A')}")
                    st.caption(f"**Type:** {paper.get('study_type', 'N/A')}")
                    if paper.get("doi"):
                        st.caption(f"DOI: {paper['doi']}")
                    if paper.get("url"):
                        st.link_button("View Paper", paper["url"])

    st.markdown("---")
    st.subheader("🧪 Clinical Trials")
    if not trials:
        st.info("No trials retrieved for this query.")
    else:
        for i, trial in enumerate(trials, 1):
            with st.expander(f"Trial {i}: {trial.get('title','No title')}"):
                st.markdown(f"**NCT ID:** {trial.get('nct_id','N/A')}")
                st.markdown(f"**Status:** {trial.get('status','N/A')} | **Phase:** {trial.get('phase','N/A')}")
                st.markdown(f"**Condition:** {trial.get('condition','N/A')}")
                st.markdown(f"**Enrollment:** {trial.get('enrollment','N/A')}")
                st.markdown(f"**Start Date:** {trial.get('start_date','N/A')}")
                if trial.get("url"):
                    st.link_button("View Registry Entry", trial["url"])


def render_history_tab():
    """Render the history and session management tab."""
    
    st.header("Research History")
    
    # Get current session history
    if st.session_state.current_session:
        history = session_service.get_conversation_history(
            st.session_state.current_session
        )
        
        if history:
            st.subheader("Current Session")
            
            for msg in history:
                role = msg["role"]
                content = msg["content"]
                timestamp = msg["timestamp"]
                
                if role == "user":
                    st.markdown(f"**🧑 User** _{timestamp}_")
                    st.info(content)
                else:
                    st.markdown(f"**🤖 Assistant** _{timestamp}_")
                    st.success(content)
        else:
            st.info("No conversation history in current session.")
    else:
        st.info("No active session. Start a new research query to create one.")
    
    st.markdown("---")
    
    # Memory bank topics
    st.subheader("🧠 Saved Research Topics")
    
    stats = memory_bank.get_statistics()
    top_topics = stats.get("top_topics", [])
    
    if top_topics:
        for topic_stat in top_topics:
            topic = topic_stat["topic"]
            entries = topic_stat["entries"]
            
            with st.expander(f"📌 {topic} ({entries} entries)", expanded=False):
                topic_results = memory_bank.retrieve_by_topic(topic, limit=5)
                
                for entry in topic_results:
                    st.markdown(f"**Query:** {entry['query']}")
                    st.caption(f"Searched: {entry['timestamp']}")
                    st.caption(f"Accessed: {entry.get('access_count', 0)} times")
                    st.markdown("---")
    else:
        st.info("No saved topics yet. Complete a research query to build your memory bank.")


if __name__ == "__main__":
    main()
