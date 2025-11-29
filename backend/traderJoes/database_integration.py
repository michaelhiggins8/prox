"""
Database integration module for Trader Joe's scraper
Handles saving scraped data to Supabase (similar to Instacart scraper)
"""

import os
import json
import time
import logging
from datetime import datetime
from typing import List, Dict, Optional
from dotenv import load_dotenv

# Load environment variables from parent directory
import pathlib
parent_env = pathlib.Path(__file__).parent.parent / '.env'
load_dotenv(parent_env)

logger = logging.getLogger(__name__)

try:
    from supabase import create_client, Client
    SUPABASE_AVAILABLE = True
except ImportError:
    SUPABASE_AVAILABLE = False
    logger.warning("Supabase not installed. Database features disabled.")


class DatabaseManager:
    """Manages database operations for the Trader Joe's scraper"""
    
    def __init__(self, table_name: str = "traderjoes_products"):
        """
        Initialize database connection
        
        Args:
            table_name: Name of the table to store products
        """
        self.table_name = table_name
        self.client = None
        
        if SUPABASE_AVAILABLE:
            self._init_supabase()
    
    def _init_supabase(self):
        """Initialize Supabase client"""
        url = os.getenv('SUPABASE_URL')
        key = os.getenv('SUPABASE_KEY')
        
        if url and key:
            try:
                self.client = create_client(url, key)
                logger.info("Supabase client initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize Supabase: {e}")
                self.client = None
        else:
            logger.warning("Supabase credentials not found in environment variables")
    
    def create_table_if_not_exists(self):
        """
        Create the products table if it doesn't exist
        
        SQL for creating the table in Supabase:
        
        CREATE TABLE IF NOT EXISTS traderjoes_products (
            id SERIAL PRIMARY KEY,
            product_name TEXT NOT NULL,
            current_price TEXT,
            product_size TEXT,
            image_link TEXT,
            product_url TEXT,
            retailer_name TEXT DEFAULT 'Trader Joe''s',
            zip_code TEXT,
            search_query TEXT,
            scraped_at TIMESTAMP DEFAULT NOW(),
            created_at TIMESTAMP DEFAULT NOW(),
            updated_at TIMESTAMP DEFAULT NOW()
        );
        
        CREATE INDEX idx_product_name ON traderjoes_products(product_name);
        CREATE INDEX idx_zip_code ON traderjoes_products(zip_code);
        CREATE INDEX idx_scraped_at ON traderjoes_products(scraped_at);
        """
        logger.info(f"Table '{self.table_name}' should be created in Supabase dashboard")
    
    def insert_products(self, products: List[Dict], zip_code: str = None, search_query: str = None) -> bool:
        """
        Insert scraped products into the database
        
        Args:
            products: List of product dictionaries
            zip_code: ZIP code used for the search
            search_query: Search query used
            
        Returns:
            True if successful, False otherwise
        """
        if not self.client or not products:
            return False
        
        try:
            # Add metadata to each product
            for product in products:
                product['zip_code'] = zip_code
                product['search_query'] = search_query
                product['created_at'] = datetime.now().isoformat()
                product['updated_at'] = datetime.now().isoformat()
            
            # Insert into Supabase
            response = self.client.table(self.table_name).insert(products).execute()
            
            logger.info(f"Successfully inserted {len(products)} products into database")
            return True
            
        except Exception as e:
            logger.error(f"Failed to insert products into database: {e}")
            return False
    
    def get_products(self, 
                    search_query: Optional[str] = None,
                    zip_code: Optional[str] = None,
                    limit: int = 100) -> List[Dict]:
        """
        Retrieve products from the database
        
        Args:
            search_query: Filter by search query
            zip_code: Filter by ZIP code
            limit: Maximum number of results
            
        Returns:
            List of product dictionaries
        """
        if not self.client:
            return []
        
        try:
            query = self.client.table(self.table_name).select("*")
            
            if search_query:
                query = query.eq('search_query', search_query)
            if zip_code:
                query = query.eq('zip_code', zip_code)
            
            query = query.order('scraped_at', desc=True).limit(limit)
            
            response = query.execute()
            return response.data
            
        except Exception as e:
            logger.error(f"Failed to retrieve products from database: {e}")
            return []
    
    def get_price_history(self, product_name: str, zip_code: Optional[str] = None) -> List[Dict]:
        """
        Get price history for a specific product
        
        Args:
            product_name: Name of the product
            zip_code: Optional ZIP code filter
            
        Returns:
            List of price history records
        """
        if not self.client:
            return []
        
        try:
            query = self.client.table(self.table_name).select(
                "product_name, current_price, product_size, zip_code, scraped_at"
            ).eq('product_name', product_name)
            
            if zip_code:
                query = query.eq('zip_code', zip_code)
            
            query = query.order('scraped_at', desc=True)
            
            response = query.execute()
            return response.data
            
        except Exception as e:
            logger.error(f"Failed to get price history: {e}")
            return []
    
    def delete_old_records(self, days: int = 30) -> bool:
        """
        Delete records older than specified days
        
        Args:
            days: Number of days to keep
            
        Returns:
            True if successful, False otherwise
        """
        if not self.client:
            return False
        
        try:
            cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
            
            response = self.client.table(self.table_name).delete().lt(
                'scraped_at', cutoff_date
            ).execute()
            
            logger.info(f"Deleted old records (older than {days} days)")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete old records: {e}")
            return False


# Enhanced scraper with database integration
class TraderJoesScraperWithDB:
    """Enhanced Trader Joe's scraper with database support"""
    
    def __init__(self, use_proxy: bool = True, headless: bool = False, use_database: bool = True):
        """
        Initialize scraper with optional database support
        
        Args:
            use_proxy: Whether to use Oxylabs proxy
            headless: Whether to run browser in headless mode
            use_database: Whether to save to database
        """
        # Import the main scraper
        from traderjoes_scraper import TraderJoesScraper
        
        self.scraper = TraderJoesScraper(use_proxy=use_proxy, headless=headless)
        self.use_database = use_database and SUPABASE_AVAILABLE
        
        if self.use_database:
            self.db = DatabaseManager()
        else:
            self.db = None
    
    def scrape_and_save(self, zip_code: str, search_queries: List[str]) -> Dict:
        """
        Scrape products and save to both CSV and database
        
        Args:
            zip_code: ZIP code for store location
            search_queries: List of products to search for
            
        Returns:
            Dictionary with scraping results
        """
        results = {
            'total_products': 0,
            'queries_processed': 0,
            'csv_file': None,
            'database_saved': False,
            'products': []
        }
        
        all_products = []
        
        try:
            for query in search_queries:
                logger.info(f"Processing search query: {query}")
                
                # Scrape products
                products = self.scraper.scrape(zip_code, query)
                
                # Save to database if enabled
                if self.db and products:
                    success = self.db.insert_products(products, zip_code, query)
                    results['database_saved'] = success or results['database_saved']
                
                all_products.extend(products)
                results['queries_processed'] += 1
                
                # Add delay between searches
                if query != search_queries[-1]:
                    time.sleep(5)
            
            # Save to CSV
            if all_products:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                csv_filename = f"traderjoes_{zip_code}_{timestamp}.csv"
                self.scraper.save_to_csv(all_products, csv_filename)
                results['csv_file'] = csv_filename
            
            results['total_products'] = len(all_products)
            results['products'] = all_products
            
        except Exception as e:
            logger.error(f"Error during scraping: {e}")
            
        finally:
            self.scraper.close()
        
        return results


if __name__ == "__main__":
    from datetime import timedelta
    
    # Example usage with database
    logger.info("Testing database integration...")
    
    # Initialize database manager
    db = DatabaseManager()
    
    # Create table (run this SQL in Supabase dashboard first)
    db.create_table_if_not_exists()
    
    # Example: Retrieve recent products
    recent_products = db.get_products(limit=10)
    if recent_products:
        logger.info(f"Found {len(recent_products)} recent products in database")
    
    # Example: Get price history for a specific product
    price_history = db.get_price_history("Organic Milk A2/A2", zip_code="60047")
    if price_history:
        logger.info(f"Found {len(price_history)} price history records")
