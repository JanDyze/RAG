#!/usr/bin/env python3
"""
IMA Content Fetcher - Comprehensive Content Extraction
Fetches all category IDs from table of contents and extracts all content
"""

import json
import os
import time
import logging
import re
from typing import List, Dict, Any
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse, parse_qs

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class IMAComprehensiveContentFetcher:
    def __init__(self):
        self.base_url = "https://www.ima.org.il"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
        # Create data directory if it doesn't exist
        os.makedirs("data", exist_ok=True)
    
    def fetch_all_category_ids(self) -> List[Dict[str, Any]]:
        """Load category IDs from the corrected TOC data"""
        logger.info("Loading category IDs from corrected TOC data...")
        
        try:
            # Load from the corrected URLs file
            toc_file = "data/ima_toc_correct_urls.json"
            if os.path.exists(toc_file):
                with open(toc_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                categories = data.get('categories', [])
                logger.info(f"Loaded {len(categories)} categories from corrected TOC data")
                return categories
            else:
                logger.warning(f"Corrected TOC file not found: {toc_file}")
                logger.info("Falling back to original fetching methods...")
                return self._fetch_from_main_page()
                
        except Exception as e:
            logger.error(f"Error loading corrected TOC data: {e}")
            logger.info("Falling back to original fetching methods...")
            return self._fetch_from_main_page()
    
    def _fetch_from_main_page(self) -> List[Dict[str, Any]]:
        """Fetch categories from the main collective agreements page"""
        logger.info("Strategy 1: Analyzing main page...")
        
        try:
            url = f"{self.base_url}/CollectiveAgreements/Default.aspx"
            response = self.session.get(url)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Look for all possible category links
            category_links = []
            
            # Multiple selectors to try
            selectors = [
                'a[href*="CategoryId="]',
                'a[href*="category"]',
                'a[href*="CollectiveAgreements"]',
                '.toc a',
                '.table-of-contents a',
                '.category a',
                '.menu a',
                'nav a',
                '.sidebar a',
                'a[href*="Default.aspx"]'
            ]
            
            for selector in selectors:
                links = soup.select(selector)
                if links:
                    logger.info(f"Found {len(links)} links using selector: {selector}")
                    for link in links:
                        href = link.get('href')
                        if href:
                            # Extract category ID from URL
                            category_id = self._extract_category_id(href)
                            if category_id:
                                title = link.get_text(strip=True)
                                if title:  # Only add if we have a title
                                    category_info = {
                                        'category_id': category_id,
                                        'title': title,
                                        'url': urljoin(self.base_url, href),
                                        'href': href,
                                        'source': 'main_page'
                                    }
                                    category_links.append(category_info)
                                    logger.info(f"Found category: {title} (ID: {category_id})")
            
            # Also look for any links that might contain category information
            all_links = soup.find_all('a', href=True)
            for link in all_links:
                href = link.get('href')
                title = link.get_text(strip=True)
                
                # Look for Hebrew text that might indicate collective agreements
                if title and any(char in title for char in 'הסכם קיבוצי עבודה שכר תנאי'):
                    category_id = self._extract_category_id(href)
                    if category_id:
                        category_info = {
                            'category_id': category_id,
                            'title': title,
                            'url': urljoin(self.base_url, href),
                            'href': href,
                            'source': 'hebrew_text_match'
                        }
                        category_links.append(category_info)
                        logger.info(f"Found Hebrew category: {title} (ID: {category_id})")
            
            logger.info(f"Strategy 1 found {len(category_links)} categories")
            return category_links
            
        except Exception as e:
            logger.error(f"Error in Strategy 1: {e}")
            return []
    
    def _fetch_from_pagination(self) -> List[Dict[str, Any]]:
        """Check for pagination or different sections"""
        logger.info("Strategy 2: Checking for pagination...")
        
        category_links = []
        
        # Try different page numbers and section parameters
        test_urls = [
            f"{self.base_url}/CollectiveAgreements/Default.aspx?page=1",
            f"{self.base_url}/CollectiveAgreements/Default.aspx?page=2",
            f"{self.base_url}/CollectiveAgreements/Default.aspx?section=all",
            f"{self.base_url}/CollectiveAgreements/Default.aspx?view=all",
            f"{self.base_url}/CollectiveAgreements/Default.aspx?type=all"
        ]
        
        for url in test_urls:
            try:
                response = self.session.get(url)
                if response.status_code == 200:
                    soup = BeautifulSoup(response.content, 'html.parser')
                    
                    # Look for category links
                    links = soup.find_all('a', href=True)
                    for link in links:
                        href = link.get('href')
                        category_id = self._extract_category_id(href)
                        if category_id:
                            title = link.get_text(strip=True)
                            if title:
                                category_info = {
                                    'category_id': category_id,
                                    'title': title,
                                    'url': urljoin(self.base_url, href),
                                    'href': href,
                                    'source': 'pagination'
                                }
                                category_links.append(category_info)
                                logger.info(f"Found pagination category: {title} (ID: {category_id})")
                
                time.sleep(0.5)  # Be respectful
                
            except Exception as e:
                logger.warning(f"Error checking pagination URL {url}: {e}")
        
        logger.info(f"Strategy 2 found {len(category_links)} categories")
        return category_links
    
    def _fetch_from_api_endpoints(self) -> List[Dict[str, Any]]:
        """Look for AJAX endpoints or API calls that might return category data"""
        logger.info("Strategy 3: Checking for API endpoints...")
        
        category_links = []
        
        # Common API endpoint patterns
        api_urls = [
            f"{self.base_url}/api/categories",
            f"{self.base_url}/api/collective-agreements",
            f"{self.base_url}/CollectiveAgreements/api/categories",
            f"{self.base_url}/ajax/categories",
            f"{self.base_url}/services/categories"
        ]
        
        for url in api_urls:
            try:
                response = self.session.get(url)
                if response.status_code == 200:
                    # Try to parse as JSON
                    try:
                        data = response.json()
                        if isinstance(data, list):
                            for item in data:
                                if 'id' in item or 'categoryId' in item:
                                    category_id = str(item.get('id') or item.get('categoryId'))
                                    title = item.get('title', item.get('name', ''))
                                    if category_id and title:
                                        category_info = {
                                            'category_id': category_id,
                                            'title': title,
                                            'url': f"{self.base_url}/CollectiveAgreements/Default.aspx?CategoryId={category_id}",
                                            'source': 'api'
                                        }
                                        category_links.append(category_info)
                                        logger.info(f"Found API category: {title} (ID: {category_id})")
                    except json.JSONDecodeError:
                        # Not JSON, try to parse as HTML
                        soup = BeautifulSoup(response.content, 'html.parser')
                        links = soup.find_all('a', href=True)
                        for link in links:
                            href = link.get('href')
                            category_id = self._extract_category_id(href)
                            if category_id:
                                title = link.get_text(strip=True)
                                if title:
                                    category_info = {
                                        'category_id': category_id,
                                        'title': title,
                                        'url': urljoin(self.base_url, href),
                                        'href': href,
                                        'source': 'api_html'
                                    }
                                    category_links.append(category_info)
                
                time.sleep(0.5)
                
            except Exception as e:
                logger.warning(f"Error checking API URL {url}: {e}")
        
        logger.info(f"Strategy 3 found {len(category_links)} categories")
        return category_links
    
    def _fetch_from_sitemap(self) -> List[Dict[str, Any]]:
        """Check for sitemap or category listing pages"""
        logger.info("Strategy 4: Checking for sitemap...")
        
        category_links = []
        
        # Common sitemap and listing URLs
        sitemap_urls = [
            f"{self.base_url}/sitemap.xml",
            f"{self.base_url}/sitemap",
            f"{self.base_url}/categories",
            f"{self.base_url}/collective-agreements",
            f"{self.base_url}/CollectiveAgreements/Categories",
            f"{self.base_url}/CollectiveAgreements/List"
        ]
        
        for url in sitemap_urls:
            try:
                response = self.session.get(url)
                if response.status_code == 200:
                    soup = BeautifulSoup(response.content, 'html.parser')
                    
                    # Look for category links
                    links = soup.find_all('a', href=True)
                    for link in links:
                        href = link.get('href')
                        category_id = self._extract_category_id(href)
                        if category_id:
                            title = link.get_text(strip=True)
                            if title:
                                category_info = {
                                    'category_id': category_id,
                                    'title': title,
                                    'url': urljoin(self.base_url, href),
                                    'href': href,
                                    'source': 'sitemap'
                                }
                                category_links.append(category_info)
                                logger.info(f"Found sitemap category: {title} (ID: {category_id})")
                
                time.sleep(0.5)
                
            except Exception as e:
                logger.warning(f"Error checking sitemap URL {url}: {e}")
        
        logger.info(f"Strategy 4 found {len(category_links)} categories")
        return category_links
    
    def _extract_category_id(self, href: str) -> str:
        """Extract category ID from various URL formats"""
        if not href:
            return None
        
        # Method 1: Look for CategoryId parameter
        if 'CategoryId=' in href:
            try:
                return href.split('CategoryId=')[1].split('&')[0]
            except:
                pass
        
        # Method 2: Look for category parameter
        if 'category=' in href:
            try:
                return href.split('category=')[1].split('&')[0]
            except:
                pass
        
        # Method 3: Look for id parameter
        if 'id=' in href:
            try:
                return href.split('id=')[1].split('&')[0]
            except:
                pass
        
        # Method 4: Extract numeric ID from URL path
        # Look for patterns like /category/123 or /agreement/456
        numeric_pattern = r'/(?:category|agreement|cat)/(\d+)'
        match = re.search(numeric_pattern, href)
        if match:
            return match.group(1)
        
        # Method 5: Extract any numeric ID from URL
        numeric_pattern = r'/(\d+)(?:/|$|\?)'
        match = re.search(numeric_pattern, href)
        if match:
            return match.group(1)
        
        return None
    
    def fetch_category_content(self, category_info: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch content for a specific category"""
        try:
            logger.info(f"Fetching content for category: {category_info['title']} (ID: {category_info['category_id']})")
            
            response = self.session.get(category_info['url'])
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Primary target: collectiveAgreements__bookContent div
            content_divs = soup.find_all('div', class_='collectiveAgreements__bookContent')
            
            if not content_divs:
                # Try alternative selectors for the same content
                alternative_selectors = [
                    'div.bookContent',
                    'div.content',
                    'div.agreement-content',
                    'div.collective-content',
                    'div.main-content',
                    'div.article-content'
                ]
                
                for selector in alternative_selectors:
                    content_divs = soup.select(selector)
                    if content_divs:
                        logger.info(f"Found content using selector: {selector}")
                        break
            
            # If still no content, look for any substantial div content
            if not content_divs:
                logger.info("No specific content divs found, searching for any substantial content...")
                all_divs = soup.find_all('div')
                content_divs = []
                
                for div in all_divs:
                    text = div.get_text(strip=True)
                    # Look for divs with substantial Hebrew content
                    hebrew_chars = sum(1 for char in text if '\u0590' <= char <= '\u05FF')
                    if len(text) > 100 and hebrew_chars > 20:  # Substantial Hebrew content
                        content_divs.append(div)
            
            content_parts = []
            for div in content_divs:
                text = div.get_text(strip=True)
                if text and len(text) > 50:  # Only include substantial content
                    content_parts.append(text)
            
            if content_parts:
                full_content = '\n\n'.join(content_parts)
                
                # Calculate content statistics
                hebrew_chars = sum(1 for char in full_content if '\u0590' <= char <= '\u05FF')
                content_length = len(full_content)
                
                logger.info(f"Found content: {content_length} chars, {hebrew_chars} Hebrew chars")
                
                return {
                    'category_id': category_info['category_id'],
                    'title': category_info['title'],
                    'url': category_info['url'],
                    'content': full_content,
                    'content_length': content_length,
                    'hebrew_chars': hebrew_chars,
                    'status': 'success'
                }
            else:
                logger.warning(f"No content found for category: {category_info['title']}")
                return {
                    'category_id': category_info['category_id'],
                    'title': category_info['title'],
                    'url': category_info['url'],
                    'content': '',
                    'content_length': 0,
                    'hebrew_chars': 0,
                    'status': 'no_content'
                }
                
        except Exception as e:
            logger.error(f"Error fetching content for category {category_info['title']}: {e}")
            return {
                'category_id': category_info['category_id'],
                'title': category_info['title'],
                'url': category_info['url'],
                'content': '',
                'content_length': 0,
                'hebrew_chars': 0,
                'status': 'error',
                'error': str(e)
            }
    
    def fetch_all_content(self) -> Dict[str, Any]:
        """Fetch all content from all categories"""
        logger.info("Starting comprehensive content fetch...")
        
        # First, fetch all category IDs
        categories = self.fetch_all_category_ids()
        
        if not categories:
            logger.error("No categories found!")
            return {
                'status': 'error',
                'message': 'No categories found',
                'fetched_data': []
            }
        
        # Note: We're using the corrected URLs from ima_toc_correct_urls.json
        logger.info(f"Using {len(categories)} categories from corrected TOC data")
        
        # Fetch content for each category
        all_content = []
        successful_fetches = 0
        
        for i, category in enumerate(categories, 1):
            logger.info(f"Processing category {i}/{len(categories)}: {category['title']}")
            
            content_data = self.fetch_category_content(category)
            all_content.append(content_data)
            
            if content_data['status'] == 'success':
                successful_fetches += 1
                logger.info(f"✓ Successfully fetched content for: {category['title']} ({content_data['content_length']} chars, {content_data['hebrew_chars']} Hebrew chars)")
            else:
                logger.warning(f"✗ Failed to fetch content for: {category['title']} (Status: {content_data['status']})")
            
            # Add delay to be respectful to the server
            time.sleep(1)
        
        # Save comprehensive results
        results = {
            'total_categories': len(categories),
            'successful_fetches': successful_fetches,
            'failed_fetches': len(categories) - successful_fetches,
            'fetched_data': all_content
        }
        
        output_file = "data/ima_content_data_corrected.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Comprehensive content fetch completed!")
        logger.info(f"Total categories: {len(categories)}")
        logger.info(f"Successful fetches: {successful_fetches}")
        logger.info(f"Failed fetches: {len(categories) - successful_fetches}")
        logger.info(f"Results saved to: {output_file}")
        
        return results

def main():
    """Main execution function"""
    fetcher = IMAComprehensiveContentFetcher()
    
    print("=== IMA COMPREHENSIVE CONTENT FETCHER ===")
    print("This will fetch ALL category IDs and their content from the IMA website.")
    print("This may take several minutes depending on the number of categories.")
    print()
    
    # Fetch all content
    results = fetcher.fetch_all_content()
    
    # Check if we have any data
    if not results or 'fetched_data' not in results:
        print(f"❌ Error: No data fetched")
        return False
    
    print("\n=== FETCH RESULTS ===")
    print(f"Total categories found: {results['total_categories']}")
    print(f"Successful content fetches: {results['successful_fetches']}")
    print(f"Failed content fetches: {results['failed_fetches']}")
    
    # Show some statistics
    successful_content = [item for item in results['fetched_data'] if item['status'] == 'success']
    if successful_content:
        total_chars = sum(item['content_length'] for item in successful_content)
        total_hebrew = sum(item['hebrew_chars'] for item in successful_content)
        avg_chars = total_chars / len(successful_content)
        
        print(f"\nContent Statistics:")
        print(f"Total characters: {total_chars:,}")
        print(f"Total Hebrew characters: {total_hebrew:,}")
        print(f"Average content length: {avg_chars:.0f} characters")
        print(f"Files saved:")
        print(f"  - data/ima_toc_correct_urls.json (corrected category URLs)")
        print(f"  - data/ima_content_data_corrected.json (all content)")
    
    print("\n✅ Content fetch completed successfully!")
    return True

if __name__ == "__main__":
    main()
