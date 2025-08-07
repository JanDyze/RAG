#!/usr/bin/env python3
"""
IMA RAG System - Main Execution Script
Enhanced Retrieval-Augmented Generation for Medical Agreements
"""

import argparse
import logging
import os
import sys
from pathlib import Path

# Add scripts directory to path
sys.path.append(str(Path(__file__).parent / "scripts"))

from config import config
from scripts.llamaindex_processor import EnhancedIMAIndexProcessor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def setup_environment():
    """Setup environment and check dependencies"""
    logger.info("Setting up IMA RAG System environment...")
    
    # Check if data directory exists
    data_dir = "data"
    if not os.path.exists(data_dir):
        logger.warning(f"Data directory {data_dir} does not exist. Creating...")
        os.makedirs(data_dir, exist_ok=True)
    
    # Check if content file exists
    if not os.path.exists(config.content_file):
        logger.error(f"Content file {config.content_file} not found!")
        logger.info("Please run the content fetcher first:")
        logger.info("python scripts/ima_content_fetcher.py")
        return False
    
    logger.info("Environment setup completed successfully")
    return True

def run_indexing():
    """Run the indexing process"""
    logger.info("Starting indexing process...")
    
    try:
        processor = EnhancedIMAIndexProcessor()
        
        # Load or create index
        index = processor.load_or_create_index()
        
        # Get and display stats
        stats = processor.get_index_stats()
        logger.info("Indexing completed successfully!")
        logger.info(f"Index Statistics:")
        for key, value in stats.items():
            logger.info(f"  {key}: {value}")
        
        # Export index info
        processor.export_index_info()
        
        return True
        
    except Exception as e:
        logger.error(f"Indexing failed: {e}")
        return False

def run_search(query: str, top_k: int = 5, use_hybrid: bool = True, vector_only: bool = False, smart: bool = True):
    """Run search with smart answer generation"""
    try:
        processor = EnhancedIMAIndexProcessor()
        
        if smart:
            if use_hybrid:
                result = processor.smart_hybrid_search(query, n_results=top_k)
                search_type = "Smart Hybrid"
            elif vector_only:
                result = processor.smart_search(query, n_results=top_k)
                search_type = "Smart Vector"
            else:
                result = processor.smart_graph_search(query, n_results=top_k)
                search_type = "Smart Graph"
            
            # Display smart answer
            print(f"\n🤖 {search_type} Answer")
            print("=" * 50)
            
            # Confidence indicator
            confidence = result['confidence']
            if confidence > 0.7:
                print(f"🎯 High Confidence: {confidence:.1%}")
            elif confidence > 0.4:
                print(f"⚠️ Medium Confidence: {confidence:.1%}")
            else:
                print(f"❌ Low Confidence: {confidence:.1%}")
            
            print(f"\n📝 Consolidated Answer:")
            print(result['answer'])
            
            print(f"\n🧠 Reasoning: {result['reasoning']}")
            
            print(f"\n📚 Sources ({len(result['sources'])}):")
            for i, source in enumerate(result['sources'], 1):
                print(f"  {i}. {source['title']}")
                print(f"     URL: {source['url']}")
                print(f"     Relevance: {source['relevance_score']:.3f}")
            
            print(f"\n📊 Search Stats:")
            print(f"  - Search Type: {result['search_type']}")
            print(f"  - Results Found: {result['result_count']}")
            print(f"  - Confidence: {confidence:.1%}")
            
        else:
            # Original raw search
            if use_hybrid:
                results = processor.hybrid_search(query, n_results=top_k)
                search_type = "Hybrid"
            elif vector_only:
                results = processor.search(query, n_results=top_k)
                search_type = "Vector"
            else:
                results = processor._graph_search(query, n_results=top_k)
                search_type = "Graph"
            
            print(f"\n📋 {search_type} Search Results ({len(results)} found)")
            print("=" * 50)
            
            for i, result in enumerate(results, 1):
                print(f"\nResult {i}: {result['metadata']['title']}")
                print(f"Content: {result['text'][:200]}...")
                print(f"URL: {result['metadata']['url']}")
                if result.get('score'):
                    print(f"Score: {result['score']:.4f}")
                print(f"Source: {result.get('source', 'unknown')}")
        
    except Exception as e:
        print(f"Search failed: {str(e)}")
        logging.error(f"Search failed: {str(e)}")

def run_web_ui():
    """Run the Streamlit web UI"""
    logger.info("Starting Streamlit web UI...")
    
    import subprocess
    import sys
    
    # Run streamlit
    cmd = [
        sys.executable, "-m", "streamlit", "run", 
        "scripts/web_ui.py",
        "--server.port", str(config.streamlit_port),
        "--server.address", config.streamlit_host
    ]
    
    try:
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to start Streamlit UI: {e}")
        return False
    except KeyboardInterrupt:
        logger.info("Web UI stopped by user")
        return True

def main():
    """Main execution function"""
    parser = argparse.ArgumentParser(
        description="IMA RAG System - Enhanced Retrieval-Augmented Generation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py index                    # Run indexing
  python main.py search "שכר רופאים"     # Run search
  python main.py web                      # Start web UI
        """
    )
    
    parser.add_argument(
        "mode",
        choices=["index", "search", "web"],
        help="Operation mode"
    )
    
    # Search mode
    parser.add_argument('--query', type=str, help='Search query')
    parser.add_argument('--top-k', type=int, default=5, help='Number of results to return')
    parser.add_argument('--hybrid', action='store_true', help='Use hybrid search (vector + graph)')
    parser.add_argument('--vector-only', action='store_true', help='Use vector search only')
    parser.add_argument('--graph-only', action='store_true', help='Use graph search only')
    parser.add_argument('--raw', action='store_true', help='Show raw results instead of smart answer')
    
    args = parser.parse_args()
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Setup environment
    if not setup_environment():
        sys.exit(1)
    
    # Run based on mode
    if args.mode == "index":
        success = run_indexing()
        sys.exit(0 if success else 1)
        
    elif args.mode == "search":
        if not args.query:
            logger.error("Query is required for search mode")
            return False
        
        # Determine search mode
        if args.vector_only:
            use_hybrid = False
            vector_only = True
        elif args.graph_only:
            use_hybrid = False
            vector_only = False
        else:
            use_hybrid = True
            vector_only = False
        
        # Determine if smart or raw
        smart = not args.raw
        
        run_search(args.query, args.top_k, use_hybrid, vector_only, smart)
        sys.exit(0) # Assuming search mode always succeeds or returns 0
        
    elif args.mode == "web":
        success = run_web_ui()
        sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
