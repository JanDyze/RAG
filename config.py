import os
from typing import Optional
from dataclasses import dataclass

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # Continue without dotenv if not installed

@dataclass
class RAGConfig:
    # File paths
    content_file: str = "data/ima_content_data_corrected.json"
    index_dir: str = "data/llamaindex_storage"
    chroma_dir: str = "data/chroma_db"
    
    # Embedding settings
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    chunk_size: int = 512
    chunk_overlap: int = 50
    
    # Search settings
    similarity_top_k: int = 5
    response_mode: str = "compact"
    
    # Graph settings
    use_graph: bool = True
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "password123"
    
    # Dynamic pattern configurations for content analysis
    keyword_patterns: dict = None
    content_patterns: dict = None
    
    # Evaluation settings
    ragas_metrics: list = None
    evaluation_questions_file: str = "data/evaluation_questions.json"
    evaluation_report_file: str = "data/evaluation_report.json"
    
    # Langfuse settings
    langfuse_public_key: Optional[str] = None
    langfuse_secret_key: Optional[str] = None
    langfuse_host: str = "https://cloud.langfuse.com"
    
    # UI settings
    streamlit_port: int = 8501
    streamlit_host: str = "localhost"
    
    def __post_init__(self):
        # Initialize dynamic patterns if not provided
        if self.keyword_patterns is None:
            self.keyword_patterns = {
                "contract_terms": ["הסכם אישי", "הסכם קיבוצי", "חוזה עבודה"],
                "health_fund_indicators": ["קופת חולים", "קופ\"ח", "בית חולים"],
                "exception_terms": ["חריגים", "יוצאים מן הכלל", "התניות", "למעט"],
                "comparison_terms": ["לעומת", "מול", "בניגוד", "השוואה"],
                "section_indicators": ["סעיף", "section", "סעיפים"]
            }
        
        if self.content_patterns is None:
            self.content_patterns = {
                "contract_indicators": ["הסכם קיבוצי", "הסכם אישי", "חוזה עבודה"],
                "exception_indicators": ["חריג", "יוצא", "בנוסף", "למעט", "למען הסר ספק"],
                "health_fund_indicators": ["קופת חולים", "קופ\"ח", "בית חולים"],
                "entity_indicators": ["רופא", "מתמחה", "מומחה", "מנהל", "סגן"]
            }
        
        if self.ragas_metrics is None:
            self.ragas_metrics = [
                "faithfulness",
                "answer_relevancy", 
                "context_relevancy",
                "context_recall",
                "answer_correctness",
                "answer_similarity"
            ]
        
        # Create directories if they don't exist
        os.makedirs("data", exist_ok=True)
        os.makedirs(self.index_dir, exist_ok=True)
        os.makedirs(self.chroma_dir, exist_ok=True)

# Global config instance
config = RAGConfig()

# Environment variables override
if os.getenv("LANGFUSE_PUBLIC_KEY"):
    config.langfuse_public_key = os.getenv("LANGFUSE_PUBLIC_KEY")
if os.getenv("LANGFUSE_SECRET_KEY"):
    config.langfuse_secret_key = os.getenv("LANGFUSE_SECRET_KEY")
if os.getenv("NEO4J_PASSWORD"):
    config.neo4j_password = os.getenv("NEO4J_PASSWORD")
