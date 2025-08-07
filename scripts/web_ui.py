import streamlit as st
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import logging
from typing import List, Dict, Any
import os

# Import our modules
from config import config
from scripts.llamaindex_processor import EnhancedIMAIndexProcessor
# from scripts.rag_evaluator import EnhancedRAGEvaluator  # Temporarily disabled due to RAGAS import issues

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RAGWebUI:
    def __init__(self):
        self.config = config
        self.processor = EnhancedIMAIndexProcessor()
        # self.evaluator = EnhancedRAGEvaluator()  # Temporarily disabled
        
        # Initialize session state
        if 'search_history' not in st.session_state:
            st.session_state.search_history = []
        if 'evaluation_results' not in st.session_state:
            st.session_state.evaluation_results = None
    
    def setup_page(self):
        """Setup Streamlit page configuration"""
        st.set_page_config(
            page_title="IMA RAG System",
            page_icon="🏥",
            layout="wide",
            initial_sidebar_state="expanded"
        )
        
        st.title("🏥 IMA Knowledge Base RAG System")
        st.markdown("**Enhanced Retrieval-Augmented Generation for Medical Agreements**")
    
    def sidebar(self):
        """Create sidebar with navigation and settings"""
        st.sidebar.title("Navigation")
        
        page = st.sidebar.selectbox(
            "Choose a page",
            ["Search & Query", "Evaluation", "Monitoring", "System Info"]
        )
        
        st.sidebar.markdown("---")
        st.sidebar.title("Settings")
        
        # Search settings
        st.sidebar.subheader("Search Settings")
        top_k = st.sidebar.slider("Number of results", 1, 10, 5)
        
        # Evaluation settings
        st.sidebar.subheader("Evaluation Settings")
        run_evaluation = st.sidebar.button("Run Evaluation")
        
        return page, top_k, run_evaluation
    
    def search_page(self, query: str, top_k: int = 5):
        """Search page with query interface and results display"""
        
        # Search mode selection
        search_mode = st.selectbox(
            "Search Mode",
            ["Smart Hybrid (Recommended)", "Smart Vector", "Smart Graph", "Raw Results"],
            help="Smart modes provide consolidated answers, Raw shows individual chunks"
        )
        
        # Perform search based on mode
        with st.spinner("Searching and analyzing..."):
            try:
                if search_mode == "Smart Hybrid (Recommended)":
                    smart_result = self.processor.smart_hybrid_search(query, n_results=top_k)
                    search_type = "Smart Hybrid Search"
                elif search_mode == "Smart Vector":
                    smart_result = self.processor.smart_search(query, n_results=top_k)
                    search_type = "Smart Vector Search"
                elif search_mode == "Smart Graph":
                    smart_result = self.processor.smart_graph_search(query, n_results=top_k)
                    search_type = "Smart Graph Search"
                else:  # Raw Results
                    results = self.processor.hybrid_search(query, n_results=top_k)
                    smart_result = None
                    search_type = "Raw Hybrid Search"
                
                # Add to search history
                st.session_state.search_history.append({
                    'query': query,
                    'results_count': smart_result['result_count'] if smart_result else len(results),
                    'search_mode': search_mode,
                    'confidence': smart_result['confidence'] if smart_result else None,
                    'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                })
                
                # Display smart answer if available
                if smart_result:
                    st.subheader(f"🤖 {search_type} Answer")
                    
                    # Confidence indicator
                    confidence = smart_result['confidence']
                    if confidence > 0.7:
                        st.success(f"🎯 High Confidence: {confidence:.1%}")
                    elif confidence > 0.4:
                        st.warning(f"⚠️ Medium Confidence: {confidence:.1%}")
                    else:
                        st.error(f"❌ Low Confidence: {confidence:.1%}")
                    
                    # Display consolidated answer
                    st.markdown("### 📝 Consolidated Answer")
                    st.markdown(smart_result['answer'])
                    
                    # Reasoning
                    st.markdown("### 🧠 Reasoning")
                    st.info(smart_result['reasoning'])
                    
                    # Sources
                    st.markdown("### 📚 Sources")
                    for i, source in enumerate(smart_result['sources'], 1):
                        with st.expander(f"Source {i}: {source['title']}", expanded=False):
                            st.markdown(f"**URL:** {source['url']}")
                            st.markdown(f"**Relevance Score:** {source['relevance_score']:.3f}")
                    
                    # Show raw results in expandable section
                    with st.expander("🔍 View Raw Search Results", expanded=False):
                        self._display_raw_results(smart_result.get('raw_results', []))
                
                else:
                    # Display raw results
                    st.subheader(f"📋 {search_type} Results ({len(results)} found)")
                    self._display_raw_results(results)
                    
            except Exception as e:
                st.error(f"Search failed: {str(e)}")
        
        # Display search history
        if st.session_state.search_history:
            st.subheader("📚 Search History")
            history_df = pd.DataFrame(st.session_state.search_history)
            st.dataframe(history_df, use_container_width=True)
    
    def _display_raw_results(self, results: List[Dict]):
        """Display raw search results in a formatted way"""
        if not results:
            st.warning("No raw results to display.")
            return
        
        for i, result in enumerate(results, 1):
            with st.container():
                col1, col2 = st.columns([4, 1])
                
                with col1:
                    st.markdown(f"**Result {i}**")
                    if 'text' in result:
                        st.markdown(result['text'])
                    elif 'content' in result:
                        st.markdown(result['content'])
                    else:
                        st.markdown(str(result))
                
                with col2:
                    if 'score' in result:
                        st.metric("Relevance", f"{result['score']:.3f}")
                    if 'metadata' in result:
                        with st.expander("Metadata"):
                            st.json(result['metadata'])
        
        st.markdown("---")
    
    def display_search_results(self, query: str, results: List[Dict]):
        """Display search results with enhanced formatting"""
        st.subheader(f"Results for: '{query}'")
        
        if not results:
            st.warning("No results found. Try rephrasing your question.")
            return
        
        for i, result in enumerate(results, 1):
            with st.container():
                col1, col2 = st.columns([4, 1])
                
                with col1:
                    st.markdown(f"**Result {i}**")
                    st.markdown(f"**Title:** {result['metadata']['title']}")
                    st.markdown(f"**Text:** {result['text'][:300]}...")
                    
                    # Metadata
                    metadata_cols = st.columns(3)
                    with metadata_cols[0]:
                        st.caption(f"Category: {result['metadata']['category_id']}")
                    with metadata_cols[1]:
                        st.caption(f"Length: {result['metadata']['content_length']} chars")
                    with metadata_cols[2]:
                        st.caption(f"Hebrew: {result['metadata']['hebrew_chars']}")
                
                with col2:
                    if result['score']:
                        st.metric("Score", f"{result['score']:.3f}")
                    st.caption(f"Source: {result['source']}")
                
                st.divider()
    
    def evaluation_page(self):
        """Evaluation page with RAGAS and LLM judge metrics"""
        st.header("📊 RAG Evaluation")
        
        st.info("⚠️ Evaluation features are temporarily disabled due to RAGAS import issues. This will be re-enabled once the evaluation dependencies are resolved.")
        
        # Placeholder for evaluation features
        st.subheader("Evaluation Features (Coming Soon)")
        st.write("""
        - **RAGAS Metrics**: Faithfulness, Answer Relevancy, Context Relevancy
        - **LLM Judge**: Automated evaluation using LLM as judge
        - **Langfuse Integration**: Performance monitoring and tracing
        - **Hebrew-Specific Evaluation**: Optimized for Hebrew content
        """)
        
        # Show system stats instead
        st.subheader("System Statistics")
        try:
            stats = self.processor.get_index_stats()
            if 'error' not in stats:
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Total Documents", stats.get('total_documents', 0))
                    st.metric("Vector Chunks", stats.get('chroma_collection_count', 0))
                with col2:
                    st.metric("Embedding Model", stats.get('embedding_model', 'N/A'))
                    st.metric("Chunk Size", stats.get('chunk_size', 0))
            else:
                st.error(f"Error loading stats: {stats['error']}")
        except Exception as e:
            st.error(f"Error: {e}")
    
    def display_evaluation_results(self, results: Dict[str, Any]):
        """Display evaluation results with visualizations"""
        st.subheader("🎯 Evaluation Results")
        
        # RAGAS Metrics
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**RAGAS Metrics**")
            ragas_data = []
            for metric, score in results['ragas_results'].items():
                ragas_data.append({'Metric': metric, 'Score': score})
            
            ragas_df = pd.DataFrame(ragas_data)
            fig = px.bar(ragas_df, x='Metric', y='Score', 
                        title="RAGAS Evaluation Metrics",
                        color='Score', color_continuous_scale='RdYlGn')
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.markdown("**LLM Judge Metrics**")
            llm_scores = results['llm_judge_results']['aggregate_scores']
            llm_data = [{'Metric': k, 'Score': v} for k, v in llm_scores.items()]
            llm_df = pd.DataFrame(llm_data)
            
            fig = px.pie(llm_df, values='Score', names='Metric',
                        title="LLM Judge Scores")
            st.plotly_chart(fig, use_container_width=True)
        
        # Overall score
        overall_score = results['overall_score']
        st.metric("Overall System Score", f"{overall_score:.3f}")
        
        # Individual question results
        st.subheader("📝 Individual Question Results")
        questions_df = pd.DataFrame({
            'Question': results['questions'],
            'RAG Answer': [ans[:100] + "..." if len(ans) > 100 else ans for ans in results['rag_answers']],
            'Ground Truth': results['ground_truths']
        })
        st.dataframe(questions_df, use_container_width=True)
    
    def display_evaluation_report(self, report: Dict[str, Any]):
        """Display evaluation report with recommendations"""
        st.subheader("📋 Evaluation Report")
        
        # Metadata
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Dataset Size", report['evaluation_metadata']['dataset_size'])
        with col2:
            st.metric("Language", report['evaluation_metadata']['language'])
        with col3:
            st.metric("Timestamp", report['evaluation_metadata']['timestamp'][:10])
        
        # Recommendations
        st.subheader("💡 Recommendations")
        for rec in report['recommendations']:
            st.info(rec)
    
    def monitoring_page(self):
        """Monitoring page with system metrics and Langfuse integration"""
        st.header("📊 System Monitoring")
        
        # System stats
        st.subheader("🔧 System Statistics")
        try:
            stats = self.processor.get_index_stats()
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Documents", stats.get('total_documents', 0))
                st.metric("Vector Chunks", stats.get('chroma_collection_count', 0))
            with col2:
                st.metric("Embedding Model", stats.get('embedding_model', 'N/A'))
                st.metric("Chunk Size", stats.get('chunk_size', 0))
            with col3:
                st.metric("Graph Enabled", "✅ Yes" if stats.get('graph_enabled', False) else "❌ No")
                st.metric("Index Type", stats.get('index_type', 'N/A'))
            with col4:
                st.metric("Status", stats.get('status', 'N/A'))
                st.metric("Chunk Overlap", stats.get('chunk_overlap', 0))
            
            # Configuration info
            st.subheader("⚙️ Configuration")
            config_data = {
                'Embedding Model': stats.get('embedding_model', 'N/A'),
                'Chunk Size': stats.get('chunk_size', 'N/A'),
                'Chunk Overlap': stats.get('chunk_overlap', 'N/A'),
                'Index Directory': stats.get('persist_directory', 'N/A'),
                'Graph Enabled': 'Yes' if stats.get('graph_enabled', False) else 'No'
            }
            
            config_df = pd.DataFrame(list(config_data.items()), 
                                   columns=['Setting', 'Value'])
            st.dataframe(config_df, use_container_width=True)
            
        except Exception as e:
            st.error(f"Error loading system stats: {str(e)}")
        
        # Connection status
        st.subheader("🔗 Connection Status")
        
        # Neo4j Status
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Neo4j Graph Database**")
            try:
                from py2neo import Graph
                graph = Graph("bolt://localhost:7687", auth=("neo4j", "password123"))
                result = graph.run("RETURN 1 as test")
                if result.data()[0]['test'] == 1:
                    st.success("✅ Connected")
                    st.info("GraphRAG functionality available")
                else:
                    st.warning("⚠️ Connection test failed")
            except Exception as e:
                st.error(f"❌ Connection failed: {str(e)}")
        
        # Langfuse Status
        with col2:
            st.markdown("**Langfuse Monitoring**")
            try:
                import os
                from langfuse import Langfuse
                
                public_key = os.getenv("LANGFUSE_PUBLIC_KEY")
                secret_key = os.getenv("LANGFUSE_SECRET_KEY")
                
                if public_key and secret_key:
                    langfuse = Langfuse(public_key=public_key, secret_key=secret_key)
                    st.success("✅ Connected")
                    st.info("Performance monitoring active")
                else:
                    st.warning("⚠️ API keys not configured")
            except Exception as e:
                st.error(f"❌ Connection failed: {str(e)}")
        
        # Search capabilities
        st.subheader("🔍 Search Capabilities")
        capabilities = [
            "✅ Vector Search (Semantic)",
            "✅ Graph Search (Relationships)", 
            "✅ Hybrid Search (Combined)",
            "✅ Hebrew Text Support",
            "✅ Real-time Results",
            "✅ Search History"
        ]
        
        for capability in capabilities:
            st.markdown(capability)
    
    def system_info_page(self):
        """System information and documentation page"""
        st.header("ℹ️ System Information")
        
        st.subheader("🏗️ Architecture")
        st.markdown("""
        **Enhanced RAG System with GraphRAG + VectorRAG**
        
        - **Vector Storage**: ChromaDB for semantic search
        - **Graph Storage**: Neo4j for knowledge graphs and relationships
        - **Embeddings**: Sentence Transformers (all-MiniLM-L6-v2)
        - **Evaluation**: RAGAS + LLM Judge + Langfuse
        - **UI**: Streamlit with real-time monitoring
        - **Search Modes**: Vector, Graph, and Hybrid search
        """)
        
        st.subheader("📚 Data Sources")
        st.markdown("""
        - **IMA Collective Agreements**: Hebrew medical regulations
        - **Content Types**: Salary, benefits, training, work conditions
        - **Language**: Hebrew with RTL support
        - **Entities**: Salary, Position, Department, Amount extraction
        """)
        
        st.subheader("🔍 Search Modes")
        search_modes = [
            "**Vector Search**: Semantic similarity using embeddings",
            "**Graph Search**: Relationship-based search using Neo4j",
            "**Hybrid Search**: Combines both approaches for enhanced results"
        ]
        
        for mode in search_modes:
            st.markdown(f"✅ {mode}")
        
        st.subheader("🔧 Features")
        features = [
            "Semantic search with Hebrew support",
            "Knowledge graph with entity relationships",
            "Hybrid vector + graph retrieval",
            "Comprehensive evaluation with RAGAS",
            "LLM-as-judge evaluation",
            "Langfuse monitoring and tracing",
            "Real-time system metrics",
            "Search history and analytics",
            "Entity extraction from Hebrew text"
        ]
        
        for feature in features:
            st.markdown(f"✅ {feature}")
        
        st.subheader("📊 Evaluation Metrics")
        metrics = [
            "Faithfulness - Answer accuracy to source",
            "Answer Relevancy - Response relevance to question",
            "Context Relevancy - Retrieved context quality",
            "Context Recall - Coverage of relevant information",
            "Answer Correctness - Factual accuracy",
            "Answer Similarity - Semantic similarity to ground truth"
        ]
        
        for metric in metrics:
            st.markdown(f"📈 {metric}")
        
        st.subheader("🕸️ GraphRAG Capabilities")
        graph_features = [
            "Entity extraction from Hebrew medical text",
            "Relationship mapping between documents and entities",
            "Category-based document organization",
            "Cypher query support for complex relationships",
            "Real-time graph database connectivity",
            "Hybrid search combining semantic and graph results"
        ]
        
        for feature in graph_features:
            st.markdown(f"🕸️ {feature}")

def main():
    st.set_page_config(
        page_title="IMA RAG System",
        page_icon="🏥",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Initialize UI
    ui = RAGWebUI()
    
    # Sidebar navigation
    st.sidebar.title("🏥 IMA RAG System")
    st.sidebar.markdown("---")
    
    page = st.sidebar.selectbox(
        "Navigation",
        ["Search & Query", "Evaluation", "Monitoring", "System Info"]
    )
    
    # Main content
    if page == "Search & Query":
        st.title("🔍 IMA Knowledge Base Searches")
        
        # Search parameters
        col1, col2 = st.columns([3, 1])
        with col1:
            query = st.text_input("Enter your search query (Hebrew supported):", placeholder="שכר רופאים מתמחים")
        with col2:
            top_k = st.number_input("Number of results:", min_value=1, max_value=10, value=5)
        
        if st.button("🔍 Search", type="primary"):
            if query:
                ui.search_page(query, top_k)
            else:
                st.warning("Please enter a search query.")
    elif page == "Evaluation":
        ui.evaluation_page()
    elif page == "Monitoring":
        ui.monitoring_page()
    elif page == "System Info":
        ui.system_info_page()

if __name__ == "__main__":
    main()
