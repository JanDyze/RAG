#!/usr/bin/env python3
"""
Docker Setup Script for IMA RAG System
Handles data preparation and system initialization for Docker deployment
"""

import os
import json
import logging
import subprocess
import time
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DockerSetup:
    def __init__(self):
        self.data_dir = Path("data")
        self.scripts_dir = Path("scripts")
        
    def check_prerequisites(self):
        """Check if Docker and Docker Compose are available"""
        logger.info("Checking Docker prerequisites...")
        
        try:
            # Check Docker
            result = subprocess.run(["docker", "--version"], 
                                  capture_output=True, text=True)
            if result.returncode == 0:
                logger.info(f"✓ Docker found: {result.stdout.strip()}")
            else:
                raise Exception("Docker not found")
                
            # Check Docker Compose
            result = subprocess.run(["docker-compose", "--version"], 
                                  capture_output=True, text=True)
            if result.returncode == 0:
                logger.info(f"✓ Docker Compose found: {result.stdout.strip()}")
            else:
                raise Exception("Docker Compose not found")
                
        except Exception as e:
            logger.error(f"❌ Prerequisites check failed: {e}")
            logger.error("Please install Docker and Docker Compose")
            return False
            
        return True
    
    def prepare_data(self):
        """Prepare data files for Docker deployment"""
        logger.info("Preparing data for Docker deployment...")
        
        # Ensure data directory exists
        self.data_dir.mkdir(exist_ok=True)
        
        # Check if we have the corrected content data
        content_file = self.data_dir / "ima_content_data_corrected.json"
        if not content_file.exists():
            logger.error("❌ Corrected content data not found!")
            logger.error("Please run the content fetcher first:")
            logger.error("  python scripts/ima_content_fetcher.py")
            return False
        
        # Check file size
        file_size = content_file.stat().st_size
        logger.info(f"✓ Content data found: {file_size:,} bytes")
        
        # Create empty directories for persistent storage
        storage_dirs = [
            self.data_dir / "llamaindex_storage",
            self.data_dir / "chroma_db"
        ]
        
        for dir_path in storage_dirs:
            dir_path.mkdir(exist_ok=True)
            logger.info(f"✓ Created directory: {dir_path}")
        
        return True
    
    def build_docker_image(self):
        """Build the Docker image"""
        logger.info("Building Docker image...")
        
        try:
            result = subprocess.run([
                "docker", "build", "-t", "ima-rag-system", "."
            ], capture_output=True, text=True)
            
            if result.returncode == 0:
                logger.info("✓ Docker image built successfully")
                return True
            else:
                logger.error(f"❌ Docker build failed: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Docker build error: {e}")
            return False
    
    def start_services(self):
        """Start the Docker services"""
        logger.info("Starting Docker services...")
        
        try:
            # Start services in background
            result = subprocess.run([
                "docker-compose", "up", "-d"
            ], capture_output=True, text=True)
            
            if result.returncode == 0:
                logger.info("✓ Docker services started successfully")
                return True
            else:
                logger.error(f"❌ Failed to start services: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Service start error: {e}")
            return False
    
    def wait_for_services(self, timeout=300):
        """Wait for services to be ready"""
        logger.info("Waiting for services to be ready...")
        
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                # Check Neo4j
                result = subprocess.run([
                    "docker-compose", "exec", "-T", "neo4j", 
                    "cypher-shell", "-u", "neo4j", "-p", "password123", 
                    "RETURN 1"
                ], capture_output=True, text=True)
                
                if result.returncode == 0:
                    logger.info("✓ Neo4j is ready")
                    
                    # Check Streamlit app
                    import requests
                    try:
                        response = requests.get("http://localhost:8501/_stcore/health", 
                                             timeout=5)
                        if response.status_code == 200:
                            logger.info("✓ Streamlit app is ready")
                            return True
                    except:
                        pass
                        
            except Exception as e:
                pass
            
            logger.info("Waiting for services... (30s)")
            time.sleep(30)
        
        logger.error("❌ Services did not become ready within timeout")
        return False
    
    def show_status(self):
        """Show the status of running services"""
        logger.info("Checking service status...")
        
        try:
            result = subprocess.run([
                "docker-compose", "ps"
            ], capture_output=True, text=True)
            
            if result.returncode == 0:
                print("\n=== DOCKER SERVICES STATUS ===")
                print(result.stdout)
            else:
                logger.error(f"Failed to get status: {result.stderr}")
                
        except Exception as e:
            logger.error(f"Status check error: {e}")
    
    def show_logs(self):
        """Show logs from the services"""
        logger.info("Showing service logs...")
        
        try:
            result = subprocess.run([
                "docker-compose", "logs", "--tail=50"
            ], capture_output=True, text=True)
            
            if result.returncode == 0:
                print("\n=== SERVICE LOGS ===")
                print(result.stdout)
            else:
                logger.error(f"Failed to get logs: {result.stderr}")
                
        except Exception as e:
            logger.error(f"Logs error: {e}")
    
    def stop_services(self):
        """Stop the Docker services"""
        logger.info("Stopping Docker services...")
        
        try:
            result = subprocess.run([
                "docker-compose", "down"
            ], capture_output=True, text=True)
            
            if result.returncode == 0:
                logger.info("✓ Docker services stopped successfully")
                return True
            else:
                logger.error(f"❌ Failed to stop services: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Service stop error: {e}")
            return False
    
    def cleanup(self):
        """Clean up Docker resources"""
        logger.info("Cleaning up Docker resources...")
        
        try:
            # Stop and remove containers
            subprocess.run(["docker-compose", "down", "-v"], 
                         capture_output=True)
            
            # Remove images
            subprocess.run(["docker", "rmi", "ima-rag-system"], 
                         capture_output=True)
            
            logger.info("✓ Cleanup completed")
            return True
            
        except Exception as e:
            logger.error(f"❌ Cleanup error: {e}")
            return False

def main():
    """Main setup function"""
    setup = DockerSetup()
    
    print("=== IMA RAG SYSTEM DOCKER SETUP ===")
    print()
    
    # Check prerequisites
    if not setup.check_prerequisites():
        return False
    
    # Prepare data
    if not setup.prepare_data():
        return False
    
    # Build image
    if not setup.build_docker_image():
        return False
    
    # Start services
    if not setup.start_services():
        return False
    
    # Wait for services
    if not setup.wait_for_services():
        logger.error("Services failed to start properly")
        setup.show_logs()
        return False
    
    # Show status
    setup.show_status()
    
    print("\n=== DEPLOYMENT COMPLETE ===")
    print("🎉 IMA RAG System is now running!")
    print()
    print("📊 Access the application:")
    print("  Web UI: http://localhost:8501")
    print("  Neo4j Browser: http://localhost:7474")
    print()
    print("🔧 Useful commands:")
    print("  View logs: docker-compose logs -f")
    print("  Stop services: docker-compose down")
    print("  Restart: docker-compose restart")
    print("  Cleanup: python scripts/docker_setup.py cleanup")
    
    return True

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "cleanup":
        setup = DockerSetup()
        setup.cleanup()
    else:
        main()
