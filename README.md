# 🏥 IMA RAG System

A comprehensive Retrieval-Augmented Generation (RAG) system for the Israel Medical Association (IMA) collective agreements and medical content.

## 🚀 Features

- **📚 Content Management**: Automated fetching and indexing of IMA collective agreements
- **🔍 Advanced Search**: Vector-based semantic search with LlamaIndex
- **🌐 Web Interface**: Streamlit-based web UI for easy interaction
- **🗄️ Graph Database**: Neo4j integration for knowledge graph capabilities
- **🐳 Docker Support**: Complete containerized deployment
- **📊 Analytics**: Comprehensive evaluation and analytics tools

## 📋 Prerequisites

- **Python 3.11+**
- **Docker & Docker Compose** (for containerized deployment)
- **Git**

## 🛠️ Installation

### Option 1: Local Development

```bash
# Clone the repository
git clone <repository-url>
cd RAG2

# Install dependencies
pip install -r requirements.txt

# Fetch content data
python scripts/ima_content_fetcher.py

# Run the web interface
python main.py web
```

### Option 2: Docker Deployment

```bash
# Clone the repository
git clone <repository-url>
cd RAG2

# Deploy with Docker
python scripts/docker_setup.py
```

## 🏗️ Architecture

### Core Components

1. **Content Fetcher** (`scripts/ima_content_fetcher.py`)
   - Automated scraping of IMA website
   - URL validation and correction
   - Content preprocessing

2. **LlamaIndex Processor** (`scripts/llamaindex_processor.py`)
   - Vector indexing with sentence transformers
   - Semantic search capabilities
   - Document chunking and embedding

3. **Web UI** (`scripts/web_ui.py`)
   - Streamlit-based interface
   - Real-time search and query
   - Results visualization

4. **RAG Evaluator** (`scripts/rag_evaluator.py`)
   - Performance evaluation
   - Search quality metrics
   - A/B testing capabilities

### Data Flow

```
IMA Website → Content Fetcher → LlamaIndex → Vector Store → Web UI
                                    ↓
                              Neo4j Graph DB
```

## 📊 Data Structure

### Content Data
- **Source**: IMA collective agreements and medical content
- **Format**: JSON with metadata and full text
- **Size**: ~225 categories, 891K characters total
- **Language**: Hebrew and English

### Index Structure
- **Vector Index**: Sentence transformer embeddings
- **Graph Database**: Neo4j for knowledge graph
- **Storage**: Persistent local storage

## 🔧 Configuration

### Main Configuration (`config.py`)

```python
# Embedding settings
embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

# Database settings
neo4j_uri: str = "bolt://localhost:7687"
neo4j_user: str = "neo4j"
neo4j_password: str = "password123"

# File paths
content_file: str = "data/ima_content_data_corrected.json"
```

## 🚀 Usage

### Web Interface

1. **Start the application**:
   ```bash
   python main.py web
   ```

2. **Access the UI**: http://localhost:8501

3. **Search features**:
   - Semantic search across all content
   - Category-based filtering
   - Real-time results

### Command Line Interface

```bash
# Content fetching
python scripts/ima_content_fetcher.py

# Index processing
python scripts/llamaindex_processor.py

# Evaluation
python scripts/rag_evaluator.py

# Docker setup
python scripts/docker_setup.py
```

## 🐳 Docker Deployment

### Quick Start

```bash
# Automated deployment
python scripts/docker_setup.py
```

### Manual Deployment

```bash
# Build and start
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f
```

### Services

- **Web UI**: http://localhost:8501
- **Neo4j Browser**: http://localhost:7474
- **Neo4j Bolt**: localhost:7687

## 📈 Performance

### Current Metrics

- **Content Categories**: 225
- **Total Characters**: 891,987
- **Hebrew Characters**: 654,024
- **Index Size**: ~50MB
- **Search Response Time**: <2 seconds

### Optimization Features

- **Caching**: Persistent vector storage
- **Chunking**: Optimal document segmentation
- **Embedding**: Multilingual sentence transformers
- **Database**: Optimized Neo4j configuration

## 🔍 Search Capabilities

### Semantic Search
- Multi-language support (Hebrew/English)
- Context-aware results
- Relevance scoring

### Advanced Features
- Category filtering
- Date-based search
- Content type filtering
- Similarity clustering

## 🛡️ Security

### Production Considerations

1. **Authentication**: Implement user authentication
2. **HTTPS**: Enable SSL/TLS encryption
3. **Database Security**: Change default passwords
4. **Network Security**: Restrict port access

### Data Privacy

- Local data storage
- No external data transmission
- Configurable retention policies

## 🧪 Testing

### Evaluation Tools

```bash
# Run RAG evaluation
python scripts/rag_evaluator.py

# Test search functionality
python scripts/test_search.py

# Validate data integrity
python scripts/validate_data.py
```

## 📝 API Documentation

### Search Endpoints

```python
# Initialize processor
processor = EnhancedIMAIndexProcessor()

# Search content
results = processor.search("query text", top_k=10)

# Get category info
category_info = processor.get_category_info(category_id)
```

## 🤝 Contributing

1. **Fork the repository**
2. **Create a feature branch**
3. **Make your changes**
4. **Add tests if applicable**
5. **Submit a pull request**

### Development Setup

```bash
# Install development dependencies
pip install -r requirements-dev.txt

# Run tests
python -m pytest tests/

# Format code
black scripts/ tests/
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

### Troubleshooting

1. **Check logs**: `docker-compose logs`
2. **Verify data**: Ensure content files exist
3. **Test connectivity**: Check Neo4j connection
4. **Review configuration**: Validate config.py settings

### Common Issues

- **Port conflicts**: Change ports in docker-compose.yml
- **Memory issues**: Adjust Neo4j memory settings
- **Model loading**: Check embedding model availability

## 📚 Documentation

- [Docker Deployment Guide](README_Docker.md)
- [API Reference](docs/API.md)
- [Configuration Guide](docs/Configuration.md)
- [Troubleshooting](docs/Troubleshooting.md)

## 🏥 About IMA

The Israel Medical Association (IMA) is the professional organization representing Israeli physicians. This system provides access to collective agreements, medical guidelines, and professional resources.

## 📞 Contact

For support or questions:
- **Issues**: GitHub Issues
- **Documentation**: Check the docs folder
- **Community**: IMA professional forums

---

**Built with ❤️ for the Israeli medical community**
