# IMA RAG System - Docker Deployment Guide

This guide explains how to deploy the IMA RAG System using Docker and Docker Compose.

## 🐳 Prerequisites

- **Docker** (version 20.10 or higher)
- **Docker Compose** (version 2.0 or higher)
- **Git** (for cloning the repository)

## 📦 Quick Start

### 1. Clone and Setup

```bash
# Clone the repository
git clone <repository-url>
cd RAG2

# Ensure you have the corrected content data
python scripts/ima_content_fetcher.py
```

### 2. Deploy with Docker

```bash
# Run the automated setup
python scripts/docker_setup.py
```

This will:
- Check Docker prerequisites
- Prepare data files
- Build the Docker image
- Start all services
- Wait for services to be ready

### 3. Access the Application

Once deployment is complete, access:

- **Web UI**: http://localhost:8501
- **Neo4j Browser**: http://localhost:7474
  - Username: `neo4j`
  - Password: `password123`

## 🏗️ Manual Deployment

If you prefer manual deployment:

### 1. Build the Image

```bash
docker build -t ima-rag-system .
```

### 2. Start Services

```bash
docker-compose up -d
```

### 3. Check Status

```bash
docker-compose ps
```

## 📊 Service Architecture

The Docker setup includes:

### Services

1. **ima_rag_app** (Port 8501)
   - Streamlit web application
   - LlamaIndex processing
   - Vector search capabilities

2. **neo4j** (Ports 7474, 7687)
   - Graph database for knowledge graph
   - APOC plugins enabled
   - Optimized memory settings

### Volumes

- `./data` → `/app/data` (persistent data storage)
- `neo4j_data` (Neo4j database files)
- `neo4j_logs` (Neo4j log files)

## 🔧 Management Commands

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f ima_rag_app
docker-compose logs -f neo4j
```

### Stop Services

```bash
docker-compose down
```

### Restart Services

```bash
docker-compose restart
```

### Update Application

```bash
# Stop services
docker-compose down

# Rebuild and start
docker-compose up -d --build
```

### Cleanup Everything

```bash
# Stop and remove everything
docker-compose down -v
docker rmi ima-rag-system

# Or use the cleanup script
python scripts/docker_setup.py cleanup
```

## 🐛 Troubleshooting

### Common Issues

#### 1. Port Already in Use

```bash
# Check what's using the ports
netstat -tulpn | grep :8501
netstat -tulpn | grep :7474

# Stop conflicting services or change ports in docker-compose.yml
```

#### 2. Memory Issues

If Neo4j runs out of memory:

```yaml
# In docker-compose.yml, adjust memory settings:
environment:
  NEO4J_dbms_memory_heap_initial__size: 256m
  NEO4J_dbms_memory_heap_max__size: 512m
  NEO4J_dbms_memory_pagecache_size: 256m
```

#### 3. Data Persistence Issues

```bash
# Check volume mounts
docker volume ls
docker volume inspect <volume_name>

# Backup data
docker run --rm -v <volume_name>:/data -v $(pwd):/backup alpine tar czf /backup/backup.tar.gz -C /data .
```

#### 4. Embedding Model Issues

If the embedding model fails to load:

```bash
# Check the logs
docker-compose logs ima_rag_app

# Try rebuilding with different model in config.py
```

### Health Checks

```bash
# Check service health
docker-compose ps

# Test Neo4j connection
docker-compose exec neo4j cypher-shell -u neo4j -p password123 "RETURN 1"

# Test web app
curl http://localhost:8501/_stcore/health
```

### Debug Mode

For debugging, run without detaching:

```bash
docker-compose up
```

## 🔒 Security Considerations

### Production Deployment

For production use:

1. **Change Default Passwords**
   ```yaml
   environment:
     NEO4J_AUTH: neo4j/your-secure-password
   ```

2. **Use Environment Variables**
   ```bash
   export NEO4J_PASSWORD=your-secure-password
   docker-compose up -d
   ```

3. **Network Security**
   - Use reverse proxy (nginx)
   - Enable HTTPS
   - Restrict access to Neo4j ports

4. **Data Backup**
   ```bash
   # Backup Neo4j data
   docker-compose exec neo4j neo4j-admin dump --database=neo4j --to=/backups/
   ```

## 📈 Performance Tuning

### Memory Optimization

```yaml
# In docker-compose.yml
services:
  neo4j:
    environment:
      NEO4J_dbms_memory_heap_initial__size: 1G
      NEO4J_dbms_memory_heap_max__size: 2G
      NEO4J_dbms_memory_pagecache_size: 1G
```

### CPU Optimization

```yaml
services:
  ima_rag_app:
    deploy:
      resources:
        limits:
          cpus: '2.0'
          memory: 4G
```

## 🔄 Updates and Maintenance

### Updating the Application

```bash
# Pull latest changes
git pull

# Rebuild and restart
docker-compose down
docker-compose up -d --build
```

### Database Maintenance

```bash
# Neo4j database maintenance
docker-compose exec neo4j neo4j-admin check-consistency

# Clear old logs
docker-compose exec neo4j neo4j-admin report
```

## 📝 Log Files

### Application Logs

```bash
# View application logs
docker-compose logs -f ima_rag_app

# Export logs
docker-compose logs ima_rag_app > app.log
```

### Neo4j Logs

```bash
# View Neo4j logs
docker-compose logs -f neo4j

# Access log files directly
docker-compose exec neo4j cat /logs/neo4j.log
```

## 🆘 Support

If you encounter issues:

1. Check the logs: `docker-compose logs`
2. Verify prerequisites: `python scripts/docker_setup.py`
3. Check system resources: `docker stats`
4. Review this troubleshooting guide

For additional support, check the main README.md file or create an issue in the repository.
