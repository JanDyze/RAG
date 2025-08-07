# 🚀 Quick Deployment Guide

## Prerequisites

- **Python 3.11+**
- **Docker & Docker Compose** (for containerized deployment)
- **Git**

## 🐳 Docker Deployment (Recommended)

### 1. Clone and Setup

```bash
git clone <your-repo-url>
cd RAG2
```

### 2. Deploy with Docker

```bash
# Automated deployment
python scripts/docker_setup.py
```

### 3. Access the Application

- **Web UI**: http://localhost:8501
- **Neo4j Browser**: http://localhost:7474

## 🖥️ Local Development

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Fetch Content Data

```bash
python scripts/ima_content_fetcher.py
```

### 3. Run the Application

```bash
python main.py web
```

## 📊 What's Included

- **225 IMA content categories**
- **891K characters of medical content**
- **Hebrew and English support**
- **Vector-based semantic search**
- **Neo4j graph database**
- **Streamlit web interface**

## 🔧 Configuration

Edit `config.py` to customize:
- Embedding models
- Database settings
- Search parameters
- File paths

## 🆘 Troubleshooting

### Common Issues

1. **Port conflicts**: Change ports in `docker-compose.yml`
2. **Memory issues**: Adjust Neo4j memory settings
3. **Model loading**: Check embedding model availability

### Useful Commands

```bash
# Check Docker status
docker-compose ps

# View logs
docker-compose logs -f

# Stop services
docker-compose down

# Rebuild and restart
docker-compose up -d --build
```

## 📚 Documentation

- [Full README](README.md)
- [Docker Guide](README_Docker.md)
- [API Documentation](docs/API.md)

---

**Ready to deploy! 🎉**
