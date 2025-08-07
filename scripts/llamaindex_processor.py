import json
import os
import re
from typing import List, Dict, Any, Optional, Tuple
from llama_index.core import (
    VectorStoreIndex, 
    Document, 
    Settings,
    StorageContext,
    load_index_from_storage
)
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.retrievers import VectorIndexRetriever
from llama_index.core.query_engine import RetrieverQueryEngine
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.vector_stores.chroma import ChromaVectorStore
import chromadb
import logging
from config import config

# GraphRAG imports
try:
    from py2neo import Graph, Node, Relationship
    GRAPH_AVAILABLE = True
except ImportError:
    GRAPH_AVAILABLE = False
    logging.warning("Neo4j graph components not available. GraphRAG will be disabled.")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EnhancedIMAIndexProcessor:
    def __init__(self):
        self.config = config
        
        # Initialize embedding model with minimal configuration
        try:
            # Use a simpler approach without device specification
            self.embedding_model = HuggingFaceEmbedding(
                model_name=self.config.embedding_model
            )
            Settings.embed_model = self.embedding_model
        except Exception as e:
            logger.error(f"Failed to initialize embedding model: {e}")
            # Try with a different model as fallback
            try:
                self.embedding_model = HuggingFaceEmbedding(
                    model_name="sentence-transformers/all-MiniLM-L6-v2"
                )
                Settings.embed_model = self.embedding_model
            except Exception as e2:
                logger.error(f"Failed to initialize fallback embedding model: {e2}")
                raise
        
        # Initialize text splitter
        self.text_splitter = SentenceSplitter(
            chunk_size=self.config.chunk_size,
            chunk_overlap=self.config.chunk_overlap
        )
        
        # Initialize storage contexts
        self._init_storage()
    
    def _init_storage(self):
        """Initialize vector storage and graph storage"""
        # Initialize ChromaDB
        self.chroma_client = chromadb.PersistentClient(path=self.config.chroma_dir)
        self.chroma_collection = self.chroma_client.get_or_create_collection(
            name="ima_agreements",
            metadata={"description": "IMA Collective Agreements Knowledge Base"}
        )
        
        # Initialize vector store
        self.vector_store = ChromaVectorStore(chroma_collection=self.chroma_collection)
        
        # Initialize graph store if enabled and available
        self.graph_store = None
        if self.config.use_graph and GRAPH_AVAILABLE:
            try:
                # Test Neo4j connection
                test_graph = Graph(
                    self.config.neo4j_uri,
                    auth=(self.config.neo4j_user, self.config.neo4j_password)
                )
                # Simple test query
                test_graph.run("RETURN 1")
                self.graph_store = test_graph
                logger.info("Graph storage initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize graph store: {e}")
                self.graph_store = None
        else:
            logger.info("Graph storage disabled or not available")
        
        logger.info("Vector storage initialized successfully")
    
    def load_content_data(self) -> List[Dict]:
        """Load the fetched IMA content data"""
        with open(self.config.content_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data['fetched_data']
    
    def create_documents(self, content_data: List[Dict]) -> List[Document]:
        """Convert IMA content to LlamaIndex Documents with enhanced metadata"""
        documents = []
        
        for doc in content_data:
            if doc['status'] != 'success' or not doc['content']:
                continue
            
            # Enhanced metadata for better retrieval
            metadata = {
                'category_id': doc['category_id'],
                'title': doc['title'],
                'url': doc['url'],
                'content_length': doc['content_length'],
                'hebrew_chars': doc['hebrew_chars'],
                'source': 'ima_agreements',
                'language': 'hebrew',
                'content_type': 'collective_agreement'
            }
            
            # Create document with enhanced metadata
            document = Document(
                text=doc['content'],
                metadata=metadata
            )
            documents.append(document)
        
        return documents
    
    def create_vector_index(self, documents: List[Document]) -> VectorStoreIndex:
        """Create vector index from documents"""
        logger.info(f"Creating vector index from {len(documents)} documents...")
        
        # Create storage context
        storage_context = StorageContext.from_defaults(
            vector_store=self.vector_store
        )
        
        # Create index with enhanced settings
        index = VectorStoreIndex.from_documents(
            documents,
            storage_context=storage_context,
            transformations=[self.text_splitter],
            show_progress=True
        )
        
        # Save index
        index.storage_context.persist(persist_dir=self.config.index_dir)
        logger.info("Vector index created and saved successfully")
        
        return index
    
    def load_or_create_index(self) -> VectorStoreIndex:
        """Load existing index or create new one"""
        if os.path.exists(self.config.index_dir) and os.path.exists(os.path.join(self.config.index_dir, "docstore.json")):
            logger.info("Loading existing index...")
            try:
                storage_context = StorageContext.from_defaults(
                    persist_dir=self.config.index_dir,
                    vector_store=self.vector_store
                )
                index = load_index_from_storage(storage_context)
                logger.info("Index loaded successfully")
                return index
            except Exception as e:
                logger.warning(f"Failed to load existing index: {e}")
                logger.info("Creating new index...")
        
        logger.info("Creating new index...")
        content_data = self.load_content_data()
        
        # Create knowledge graph if enabled
        if self.config.use_graph:
            logger.info("Creating knowledge graph...")
            self.create_knowledge_graph(content_data)
        
        documents = self.create_documents(content_data)
        return self.create_vector_index(documents)
    
    def create_query_engine(self, vector_index: VectorStoreIndex) -> RetrieverQueryEngine:
        """Create query engine with retrieval"""
        
        # Vector retriever
        vector_retriever = VectorIndexRetriever(
            index=vector_index,
            similarity_top_k=self.config.similarity_top_k
        )
        
        # Create query engine
        query_engine = RetrieverQueryEngine.from_args(
            retriever=vector_retriever,
            response_mode=self.config.response_mode
        )
        
        return query_engine
    
    def search(self, query: str, n_results: int = 5) -> List[Dict]:
        """Enhanced search with vector retrieval"""
        vector_index = self.load_or_create_index()
        
        # Use retriever directly instead of query engine to avoid LLM dependency
        vector_retriever = VectorIndexRetriever(
            index=vector_index,
            similarity_top_k=n_results
        )
        
        # Perform retrieval
        retrieved_nodes = vector_retriever.retrieve(query)
        
        # Format results with enhanced metadata
        results = []
        for node in retrieved_nodes:
            result = {
                'text': node.text,
                'metadata': node.metadata,
                'score': getattr(node, 'score', None),
                'node_id': node.node_id,
                'source': 'vector_retrieval'
            }
            results.append(result)
        
        return results
    
    def hybrid_search(self, query: str, n_results: int = 5) -> List[Dict]:
        """Hybrid search combining vector and graph retrieval"""
        vector_results = self.search(query, n_results)
        
        # Add graph-based results if available
        if self.config.use_graph and GRAPH_AVAILABLE:
            graph_results = self._graph_search(query, n_results)
            
            # Combine and deduplicate results
            combined_results = self._combine_results(vector_results, graph_results, n_results)
            return combined_results
        
        return vector_results
    
    def generate_smart_answer(self, query: str, results: List[Dict], search_type: str = "hybrid") -> Dict:
        """
        Generate a smart, consolidated answer from search results
        """
        if not results:
            return {
                "answer": "לא נמצאו תוצאות רלוונטיות לשאלה שלך.",
                "confidence": 0.0,
                "sources": [],
                "reasoning": "החיפוש לא החזיר תוצאות מתאימות"
            }
        
        # Extract key information from results
        relevant_chunks = []
        sources = []
        
        for result in results:
            chunk_info = {
                "content": result['text'],
                "title": result['metadata']['title'],
                "url": result['metadata']['url'],
                "category": result['metadata']['category_id'],
                "score": result.get('score', 0.0),
                "source": result.get('source', 'unknown')
            }
            relevant_chunks.append(chunk_info)
            sources.append({
                "title": result['metadata']['title'],
                "url": result['metadata']['url'],
                "relevance_score": result.get('score', 0.0)
            })
        
        # Analyze query intent
        query_intent = self._analyze_query_intent(query)
        
        # Generate consolidated answer based on intent and results
        answer, reasoning = self._consolidate_answer(query, query_intent, relevant_chunks)
        
        # Calculate confidence based on result quality and relevance
        confidence = self._calculate_confidence(relevant_chunks, query_intent)
        
        return {
            "answer": answer,
            "confidence": confidence,
            "sources": sources,
            "reasoning": reasoning,
            "search_type": search_type,
            "result_count": len(results)
        }
    
    def _analyze_query_intent(self, query: str) -> Dict:
        """Analyze the intent of the query dynamically"""
        intent = {
            "type": "general",
            "entities": [],
            "keywords": [],
            "requires_comparison": False,
            "requires_exceptions": False,
            "target_fund": None,
            "specific_sections": [],
            "detected_entities": []
        }
        
        # Use dynamic keyword patterns from config
        keyword_patterns = self.config.keyword_patterns
        
        query_lower = query.lower()
        
        # Dynamically detect entities and keywords
        for category, patterns in keyword_patterns.items():
            for pattern in patterns:
                if pattern in query_lower:
                    intent["keywords"].append(pattern)
                    intent["detected_entities"].append(category)
        
        # Determine intent type based on detected patterns
        if any(entity in intent["detected_entities"] for entity in ["contract_terms"]):
            intent["type"] = "contract_comparison"
            intent["requires_comparison"] = True
        
        if any(entity in intent["detected_entities"] for entity in ["exception_terms"]):
            intent["requires_exceptions"] = True
        
        if any(entity in intent["detected_entities"] for entity in ["health_fund_indicators"]):
            intent["type"] = "health_fund_specific"
        
        # Extract specific sections mentioned
        if any(entity in intent["detected_entities"] for entity in ["section_indicators"]):
            section_matches = re.findall(r'(\d+\.\d+)', query)
            if section_matches:
                intent["specific_sections"] = section_matches
        
        return intent
    
    def _consolidate_answer(self, query: str, intent: Dict, chunks: List[Dict]) -> Tuple[str, str]:
        """Consolidate search results into a coherent answer dynamically"""
        
        # Extract and categorize relevant information
        provisions = []
        exceptions = []
        specific_entities = []
        general_info = []
        reasoning = []
        
        # Use dynamic content patterns from config
        content_patterns = self.config.content_patterns
        
        for chunk in chunks:
            content = chunk["content"]
            title = chunk["title"]
            score = chunk.get('score', 0.0)
            
            # Dynamically categorize content based on patterns
            content_lower = content.lower()
            
            # Check for contract-related information
            if any(pattern in content_lower for pattern in content_patterns["contract_indicators"]):
                provisions.append({
                    "content": content,
                    "title": title,
                    "score": score,
                    "type": "contract_info"
                })
                reasoning.append(f"נמצא מידע על הסכמים ב-{title}")
            
            # Check for health fund specific information
            if any(pattern in content_lower for pattern in content_patterns["health_fund_indicators"]):
                specific_entities.append({
                    "content": content,
                    "title": title,
                    "score": score,
                    "type": "health_fund_specific"
                })
                reasoning.append(f"נמצא מידע ספציפי לקופת חולים ב-{title}")
            
            # Check for exceptions
            if intent["requires_exceptions"] and any(pattern in content_lower for pattern in content_patterns["exception_indicators"]):
                exceptions.append({
                    "content": content,
                    "title": title,
                    "score": score,
                    "type": "exception_info"
                })
                reasoning.append(f"נמצאו חריגים ב-{title}")
            
            # General information
            general_info.append({
                "content": content,
                "title": title,
                "score": score
            })
        
        # Generate structured answer dynamically
        answer_parts = []
        
        # Add specific entity information if available
        if specific_entities:
            answer_parts.append("**הוראות ספציפיות:**")
            for entity in specific_entities[:2]:  # Limit to 2 most relevant
                answer_parts.append(f"• {entity['content'][:300]}...")
            answer_parts.append("")
        
        # Add contract provisions
        if provisions:
            answer_parts.append("**הסכמים אישיים מול קיבוציים:**")
            for provision in provisions[:2]:
                answer_parts.append(f"• {provision['content'][:300]}...")
            answer_parts.append("")
        
        # Add exceptions
        if exceptions:
            answer_parts.append("**חריגים והתניות:**")
            for exception in exceptions[:2]:
                answer_parts.append(f"• {exception['content'][:300]}...")
            answer_parts.append("")
        
        # If no specific information found, provide general info
        if not answer_parts:
            answer_parts.append("**מידע כללי שנמצא:**")
            for info in general_info[:3]:
                answer_parts.append(f"• {info['content'][:200]}...")
            reasoning.append("לא נמצא מידע ספציפי, הצגת מידע כללי")
        
        # Add recommendations based on intent
        if intent["requires_comparison"]:
            answer_parts.append("\n💡 **המלצה:** למידע מפורט יותר על הסכמים אישיים מול קיבוציים, מומלץ לבדוק את הסעיפים הספציפיים בהסכמים הרלוונטיים.")
        
        answer = "\n".join(answer_parts)
        reasoning_text = " | ".join(reasoning) if reasoning else "ניתוח המידע הושלם"
        
        return answer, reasoning_text
    
    def _calculate_confidence(self, chunks: List[Dict], intent: Dict) -> float:
        """Calculate confidence score based on result quality"""
        if not chunks:
            return 0.0
        
        # Base confidence on average score
        avg_score = sum(chunk.get('score', 0.0) for chunk in chunks) / len(chunks)
        
        # Boost confidence if we found relevant entities
        entity_boost = 0.1 if intent["entities"] else 0.0
        
        # Boost if we found specific intent matches
        intent_boost = 0.2 if intent["type"] != "general" else 0.0
        
        confidence = min(1.0, avg_score + entity_boost + intent_boost)
        return confidence
    
    def _graph_search(self, query: str, n_results: int) -> List[Dict]:
        """Graph-based search using Neo4j"""
        try:
            graph = Graph(
                self.config.neo4j_uri,
                auth=(self.config.neo4j_user, self.config.neo4j_password)
            )
            
            # Cypher query to find relevant documents
            cypher_query = """
            MATCH (d:Document)-[:CONTAINS]->(e)
            WHERE e.name CONTAINS $query OR d.title CONTAINS $query
            RETURN d, e
            LIMIT $limit
            """
            
            result = graph.run(cypher_query, query=query, limit=n_results)
            
            graph_results = []
            for record in result:
                doc_data = record['d']
                entity_data = record['e']
                
                graph_results.append({
                    'text': f"Document: {doc_data['title']} - Entity: {entity_data['name']}",
                    'metadata': {
                        'title': doc_data['title'],
                        'category_id': doc_data.get('category_id', ''),
                        'url': doc_data.get('url', ''),
                        'source': 'graph_retrieval'
                    },
                    'score': 0.5,  # Default score for graph results
                    'node_id': f"graph_{doc_data.identity}",
                    'source': 'graph_retrieval'
                })
            
            return graph_results
            
        except Exception as e:
            logger.error(f"Graph search failed: {e}")
            return []
    
    def _combine_results(self, vector_results: List[Dict], graph_results: List[Dict], n_results: int) -> List[Dict]:
        """Combine vector and graph results with deduplication"""
        combined = []
        
        # Add vector results
        for result in vector_results:
            result['source'] = 'hybrid_vector'
            combined.append(result)
        
        # Add graph results (avoid duplicates)
        for graph_result in graph_results:
            # Check if similar result already exists
            is_duplicate = False
            for existing in combined:
                if (existing['metadata']['title'] == graph_result['metadata']['title'] and
                    existing['source'] == 'hybrid_vector'):
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                combined.append(graph_result)
        
        # Sort by score and return top n
        combined.sort(key=lambda x: x.get('score', 0), reverse=True)
        return combined[:n_results]
    
    def get_index_stats(self) -> Dict[str, Any]:
        """Get comprehensive statistics about the indexed data"""
        try:
            index = self.load_or_create_index()
            
            # Get document count from docstore
            doc_count = len(index.docstore.docs) if hasattr(index.docstore, 'docs') else 0
            
            # Get ChromaDB collection count
            chroma_count = self.chroma_collection.count()
            
            stats = {
                'total_documents': doc_count,
                'chroma_collection_count': chroma_count,
                'persist_directory': self.config.index_dir,
                'embedding_model': self.config.embedding_model,
                'chunk_size': self.config.chunk_size,
                'chunk_overlap': self.config.chunk_overlap,
                'graph_enabled': self.config.use_graph,
                'index_type': 'vector_store',
                'status': 'active'
            }
            return stats
        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            return {'error': str(e)}
    
    def export_index_info(self, output_file: str = "data/index_info.json"):
        """Export detailed index information"""
        stats = self.get_index_stats()
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(stats, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Index information exported to {output_file}")

    def create_knowledge_graph(self, content_data: List[Dict]):
        """Create knowledge graph from IMA documents"""
        if not self.graph_store or not GRAPH_AVAILABLE:
            logger.warning("Graph store not available, skipping knowledge graph creation")
            return
        
        try:
            # Connect to Neo4j
            graph = Graph(
                self.config.neo4j_uri,
                auth=(self.config.neo4j_user, self.config.neo4j_password)
            )
            
            # Clear existing graph
            graph.run("MATCH (n) DETACH DELETE n")
            logger.info("Cleared existing graph")
            
            # Create entities and relationships
            for doc in content_data:
                if doc['status'] != 'success' or not doc['content']:
                    continue
                
                # Create document node
                doc_node = Node("Document",
                    title=doc['title'],
                    category_id=doc['category_id'],
                    url=doc['url'],
                    content_length=doc['content_length'],
                    hebrew_chars=doc['hebrew_chars']
                )
                graph.create(doc_node)
                
                # Extract entities from content (simplified)
                entities = self._extract_entities(doc['content'])
                
                # Create entity nodes and relationships
                for entity_type, entity_value in entities.items():
                    entity_node = Node(entity_type, name=entity_value)
                    graph.merge(entity_node, entity_type, "name")
                    
                    # Create relationship between document and entity
                    rel = Relationship(doc_node, "CONTAINS", entity_node)
                    graph.create(rel)
                
                # Create relationships between documents based on categories
                if doc['category_id']:
                    category_node = Node("Category", name=doc['category_id'])
                    graph.merge(category_node, "Category", "name")
                    
                    cat_rel = Relationship(doc_node, "BELONGS_TO", category_node)
                    graph.create(cat_rel)
            
            logger.info(f"Knowledge graph created with {len(content_data)} documents")
            
        except Exception as e:
            logger.error(f"Error creating knowledge graph: {e}")
    
    def _extract_entities(self, text: str) -> Dict[str, List[str]]:
        """Extract entities from Hebrew text (simplified implementation)"""
        entities = {
            'Salary': [],
            'Position': [],
            'Department': [],
            'Date': [],
            'Amount': []
        }
        
        # Simple entity extraction (in production, use NER models)
        words = text.split()
        
        # Extract salary-related terms
        salary_keywords = ['שכר', 'משכורת', 'תוספת', 'בונוס', 'מענק']
        for word in words:
            if any(keyword in word for keyword in salary_keywords):
                entities['Salary'].append(word)
        
        # Extract position-related terms
        position_keywords = ['רופא', 'מתמחה', 'מומחה', 'מנהל', 'סגן']
        for word in words:
            if any(keyword in word for keyword in position_keywords):
                entities['Position'].append(word)
        
        # Extract amounts (numbers with currency)
        import re
        amount_pattern = r'\d+[,\d]*\s*ש"ח'
        amounts = re.findall(amount_pattern, text)
        entities['Amount'].extend(amounts)
        
        return entities

    def smart_search(self, query: str, n_results: int = 5) -> Dict:
        """Smart search that returns consolidated answer"""
        results = self.search(query, n_results)
        return self.generate_smart_answer(query, results, "vector")
    
    def smart_hybrid_search(self, query: str, n_results: int = 5) -> Dict:
        """Smart hybrid search that returns consolidated answer"""
        results = self.hybrid_search(query, n_results)
        return self.generate_smart_answer(query, results, "hybrid")
    
    def smart_graph_search(self, query: str, n_results: int = 5) -> Dict:
        """Smart graph search that returns consolidated answer"""
        results = self._graph_search(query, n_results)
        return self.generate_smart_answer(query, results, "graph")

def main():
    processor = EnhancedIMAIndexProcessor()
    
    print("=== ENHANCED LLAMAINDEX IMA KNOWLEDGE BASE PROCESSING ===")
    
    # Load or create index
    index = processor.load_or_create_index()
    
    # Get stats
    stats = processor.get_index_stats()
    print(f"\nIndex Statistics:")
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    # Export index info
    processor.export_index_info()
    
    # Test search
    print("\n=== TESTING ENHANCED SEARCH ===")
    test_queries = [
        "שכר רופאים מתמחים",
        "הסכמים קיבוציים",
        "תנאי העסקה",
        "חופשות שנתיות"
    ]
    
    for query in test_queries:
        print(f"\nQuery: '{query}'")
        results = processor.search(query, n_results=3)
        
        for i, result in enumerate(results, 1):
            print(f"\nResult {i}:")
            print(f"  Title: {result['metadata']['title']}")
            print(f"  Text: {result['text'][:200]}...")
            if result['score']:
                print(f"  Score: {result['score']:.4f}")
            print(f"  Source: {result['source']}")

if __name__ == "__main__":
    main()
