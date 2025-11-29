# traderjoes_scraper.py

"""
Trader Joe's Website Scraper
Built using Oxylabs residential proxies and Selenium
Based on the Instacart scraper architecture
"""

import os
import time
import json
import re
from decimal import Decimal, InvalidOperation
import pandas as pd
from datetime import datetime
from typing import List, Dict, Optional
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException
from webdriver_manager.chrome import ChromeDriverManager
import logging

# NEW: DB imports
import psycopg2
import psycopg2.extras

# Load environment variables from parent directory
import pathlib
parent_env = pathlib.Path(__file__).parent.parent / '.env'
load_dotenv(parent_env, override=True)

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('traderjoes_scraper.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# ========= SUPABASE/POSTGRES HELPERS (mirrors Instacart) =========

def get_db_connection():
    """
    Create and return a database connection using DATABASE_URL from environment.
    Supabase typically requires SSL; ensure your DATABASE_URL contains sslmode=require.
    """
    database_url = os.getenv('DATABASE_URL')
    if not database_url:
        # Fallback only if you want a hard-coded default (remove if not desired)
        database_url = "postgresql://postgres:$Cville2016$@db.yhyaslxqzwqptknmybqa.supabase.co:5432/postgres?sslmode=require"
    elif "sslmode" not in database_url:
        sep = "&" if "?" in database_url else "?"
        database_url = f"{database_url}{sep}sslmode=require"

    return psycopg2.connect(database_url)

def insert_items_to_db(records):
    """
    Efficiently bulk insert items into the flyer_deals table.

    Expects each record to be a tuple of:
        (retailer, zip_code, product_name, product_price, product_size, image_link)
    """
    if not records:
        logger.info("No records to insert.")
        return

    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            psycopg2.extras.execute_values(
                cur,
                "INSERT INTO flyer_deals (retailer, zip_code, product_name, product_price, product_size, image_link) VALUES %s",
                records
            )
        conn.commit()
        logger.info(f"Inserted {len(records)} rows into flyer_deals.")
    except Exception as e:
        logger.error(f"Failed to insert items to database: {e}")
        raise
    finally:
        conn.close()

def parse_price_to_numeric(price_str: Optional[str]) -> Optional[Decimal]:
    """
    Convert price strings like "$2.79", "$11.99", "$8.82/lb", "N/A", "No Sale"
    to a Decimal (or None for non-numeric). Picks the first numeric occurrence.
    """
    if not price_str or price_str in ("N/A", "No Sale"):
        return None

    m = re.search(r'\d+(?:\.\d+)?', str(price_str).replace(',', ''))
    if not m:
        return None

    try:
        return Decimal(m.group(0))
    except InvalidOperation:
        return None

def map_traderjoes_products_for_db(products: List[Dict], zip_code_str: str) -> List[tuple]:
    """
    Map Trader Joe's product dicts to tuples for flyer_deals insert.

    Trader Joe's product dict structure (from extract_product_data):
        product_name, current_price, product_size, image_link, retailer_name, scraped_at, product_url

    DB expects:
        retailer, zip_code, product_name, product_price (numeric), product_size, image_link
    """
    mapped = []
    for p in products:
        retailer = p.get("retailer_name", "Trader Joe's")
        name = p.get("product_name", "N/A")
        raw_price = p.get("current_price", None)
        price_numeric = parse_price_to_numeric(raw_price)
        product_size = p.get("product_size", None)
        image_link = p.get("image_link", None)

        mapped.append((retailer, zip_code_str, name, price_numeric, product_size, image_link))
    return mapped

# ============================ SCRAPER ============================

class TraderJoesScraper:
    """Scraper for Trader Joe's website with proxy support"""
    
    BASE_URL = "https://www.traderjoes.com/home"
    
    def __init__(self, use_proxy: bool = True, headless: bool = False):
        """
        Initialize the Trader Joe's scraper
        
        Args:
            use_proxy: Whether to use Oxylabs proxy
            headless: Whether to run browser in headless mode
        """
        self.use_proxy = use_proxy
        self.headless = headless
        self.driver = None
        self.wait = None
        self.products = []
        
    def setup_driver(self):
        """Set up Chrome driver with Oxylabs proxy if enabled"""
        logger.info("Setting up Chrome driver...")
        
        chrome_options = webdriver.ChromeOptions()
        
        # Add stealth options to avoid detection
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--window-size=1920,1080')
        
        # User agent to appear more human-like
        chrome_options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        if self.headless:
            chrome_options.add_argument('--headless=new')
            
        if self.use_proxy:
            # Oxylabs residential proxy configuration
            proxy_username = os.getenv('USERNAME')
            proxy_password = os.getenv('PASSWORD')
            
            if not proxy_username or not proxy_password:
                logger.warning("Proxy credentials not found in .env file. Running without proxy.")
                self.use_proxy = False
            else:
                proxy_endpoint = 'pr.oxylabs.io:7777'
                proxy_url = f"http://{proxy_username}:{proxy_password}@{proxy_endpoint}"
                chrome_options.add_argument(f'--proxy-server={proxy_url}')
                logger.info(f"Using Oxylabs proxy: {proxy_endpoint}")
        
        # Initialize driver
        try:
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.wait = WebDriverWait(self.driver, 20)
            
            # Execute stealth JavaScript
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            logger.info("Chrome driver setup complete")
        except Exception as e:
            logger.error(f"Failed to setup Chrome driver: {e}")
            raise
    
    def navigate_to_homepage(self):
        """Navigate to Trader Joe's homepage"""
        logger.info(f"Navigating to {self.BASE_URL}")
        self.driver.get(self.BASE_URL)
        time.sleep(3)  # Wait for page to load
        
    def set_location(self, zip_code: str):
        """
        Set the store location using zip code
        
        Args:
            zip_code: ZIP code to set for store location
        """
        logger.info(f"Setting location to ZIP: {zip_code}")
        
        try:
            # Click on location button
            location_button = self.wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "div.Store_store__text__3olPG a"))
            )
            location_button.click()
            logger.info("Clicked location button")
            time.sleep(3)
            
            # Enter ZIP code in search field
            search_field = self.wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "input.SearchField_searchField__inputText__2IH6E"))
            )
            search_field.clear()
            search_field.send_keys(zip_code)
            search_field.send_keys(Keys.RETURN)
            logger.info(f"Entered ZIP code: {zip_code}")
            time.sleep(3)
            
            # Click "Set as my store" button for first result
            set_store_button = self.wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "button.StoreCard_storeCard__button__107dZ"))
            )
            set_store_button.click()
            logger.info("Set store location")
            time.sleep(2)
            
            # Close the location modal (click X button)
            close_button = self.wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "div.SearchField_searchField__closeIcon__NySsL"))
            )
            close_button.click()
            logger.info("Closed location modal")
            time.sleep(2)
            
        except TimeoutException as e:
            logger.error(f"Timeout while setting location: {e}")
            # Try alternative selectors or continue without setting location
        except Exception as e:
            logger.error(f"Error setting location: {e}")
    
    def search_products(self, search_query: str):
        """
        Search for products on Trader Joe's website
        
        Args:
            search_query: Product name to search for
        """
        logger.info(f"Searching for: {search_query}")
        
        try:
            # Click search button to open search field
            search_button = self.wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "button.Search_action__2LXEg"))
            )
            search_button.click()
            logger.info("Clicked search button")
            time.sleep(2)
            
            # Enter search query
            search_input = self.wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "input.SearchField_searchField__inputText__2IH6E"))
            )
            search_input.clear()
            search_input.send_keys(search_query)
            search_input.send_keys(Keys.RETURN)
            logger.info(f"Entered search query: {search_query}")
            time.sleep(3)
            
            # Click "All Products" button if available
            try:
                all_products_button = self.wait.until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "button.SearchResults_searchResults__sectionButton__2pbDw"))
                )
                if "All Products" in all_products_button.text:
                    all_products_button.click()
                    logger.info("Clicked 'All Products' button")
                    time.sleep(5)
            except TimeoutException:
                logger.info("'All Products' button not found, continuing with default results")
                
        except Exception as e:
            logger.error(f"Error during product search: {e}")
            raise
    
    def scrape_product_cards(self) -> List[Dict]:
        """
        Scrape product information from search result cards
        
        Returns:
            List of dictionaries containing product information
        """
        logger.info("Scraping product cards...")
        products = []
        
        try:
            # Wait for product cards to load
            self.wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "a.SearchResultCard_searchResultCard__titleLink__2nz6x"))
            )
            
            # Find all product cards on the page
            product_cards = self.driver.find_elements(By.CSS_SELECTOR, "article[class*='SearchResultCard']")
            logger.info(f"Found {len(product_cards)} product cards")
            
            for i, card in enumerate(product_cards, 1):
                try:
                    product_data = self.extract_product_data(card)
                    if product_data:
                        products.append(product_data)
                        logger.info(f"Scraped product {i}/{len(product_cards)}: {product_data['product_name']}")
                except Exception as e:
                    logger.warning(f"Error scraping product card {i}: {e}")
                    continue
            
            logger.info(f"Successfully scraped {len(products)} products")
            
        except TimeoutException:
            logger.error("No product cards found on the page")
        except Exception as e:
            logger.error(f"Error scraping product cards: {e}")
            
        return products
    
    def extract_product_data(self, card_element) -> Optional[Dict]:
        """
        Extract data from a single product card
        
        Args:
            card_element: Selenium WebElement of the product card
            
        Returns:
            Dictionary containing product information
        """
        product_data = {
            'product_name': 'N/A',
            'current_price': 'N/A',
            'product_size': 'N/A',
            'image_link': 'N/A',
            'retailer_name': 'Trader Joe\'s',
            'scraped_at': datetime.now().isoformat()
        }
        
        try:
            # Extract product name
            try:
                name_element = card_element.find_element(By.CSS_SELECTOR, "a.SearchResultCard_searchResultCard__titleLink__2nz6x")
                product_data['product_name'] = name_element.text.strip()
                product_data['product_url'] = name_element.get_attribute('href')
            except NoSuchElementException:
                pass
            
            # Extract price
            try:
                price_element = card_element.find_element(By.CSS_SELECTOR, "span.ProductPrice_productPrice__price__3-50j")
                product_data['current_price'] = price_element.text.strip()
            except NoSuchElementException:
                pass
            
            # Extract product size
            try:
                size_element = card_element.find_element(By.CSS_SELECTOR, "span.ProductPrice_productPrice__unit__2jvkA")
                product_data['product_size'] = size_element.text.strip()
            except NoSuchElementException:
                pass
            
            # Extract image link
            try:
                image_element = card_element.find_element(By.CSS_SELECTOR, "img")
                product_data['image_link'] = image_element.get_attribute('src')
                if not product_data['image_link']:
                    product_data['image_link'] = image_element.get_attribute('srcoriginal')
            except NoSuchElementException:
                pass
            
            return product_data
            
        except Exception as e:
            logger.error(f"Error extracting product data: {e}")
            return None
    
    def save_to_csv(self, products: List[Dict], filename: Optional[str] = None):
        """
        Save scraped products to CSV file
        
        Args:
            products: List of product dictionaries
            filename: Optional custom filename
        """
        if not products:
            logger.warning("No products to save")
            return
            
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"traderjoes_products_{timestamp}.csv"
        
        df = pd.DataFrame(products)
        df.to_csv(filename, index=False)
        logger.info(f"Saved {len(products)} products to {filename}")
    
    def scrape(self, zip_code: str, search_query: str) -> List[Dict]:
        """
        Main scraping method that orchestrates the entire process
        
        Args:
            zip_code: ZIP code for store location
            search_query: Product to search for
            
        Returns:
            List of scraped product dictionaries
        """
        try:
            # Setup driver if not already done
            if not self.driver:
                self.setup_driver()
            
            # Navigate to homepage
            self.navigate_to_homepage()
            
            # Set store location
            self.set_location(zip_code)
            
            # Search for products
            self.search_products(search_query)
            
            # Scrape product cards
            products = self.scrape_product_cards()
            
            # Store products internally
            self.products.extend(products)
            
            return products
            
        except Exception as e:
            logger.error(f"Scraping failed: {e}")
            raise
        
    def close(self):
        """Close the browser and clean up resources"""
        if self.driver:
            self.driver.quit()
            logger.info("Browser closed")


def main():
    """Example usage of the Trader Joe's scraper"""
    
    # Configuration
    USE_PROXY = True  # Set to True to use Oxylabs proxy
    HEADLESS = False  # Set to True to run in headless mode
    
    # Search parameters
    ZIP_CODE = "60047"  # Example: Lake Zurich, IL
    SEARCH_QUERIES = ["milk", "bread", "eggs", "cheese"]  # Products to search
    
    # Initialize scraper
    scraper = TraderJoesScraper(use_proxy=USE_PROXY, headless=HEADLESS)
    
    try:
        all_products = []
        
        # Scrape each search query
        for query in SEARCH_QUERIES:
            logger.info(f"\n{'='*50}")
            logger.info(f"Searching for: {query}")
            logger.info(f"{'='*50}")
            
            products = scraper.scrape(ZIP_CODE, query)
            all_products.extend(products)
            
            # Add delay between searches to be respectful
            if query != SEARCH_QUERIES[-1]:
                logger.info("Waiting before next search...")
                time.sleep(5)
        
        # Save all products to CSV
        scraper.save_to_csv(all_products, "traderjoes_all_products.csv")

        # ===== NEW: Insert into Supabase like Instacart =====
        # Extract a 5-digit ZIP if ZIP_CODE is an address string
        zip_only = re.search(r'\b\d{5}\b', ZIP_CODE)
        zip_for_db = zip_only.group(0) if zip_only else ZIP_CODE

        rows = map_traderjoes_products_for_db(all_products, zip_code_str=zip_for_db)
        insert_items_to_db(rows)
        # ================================================

        # Print summary
        logger.info(f"\n{'='*50}")
        logger.info(f"SCRAPING COMPLETE")
        logger.info(f"Total products scraped: {len(all_products)}")
        logger.info(f"{'='*50}")
        
        # Display sample of results
        if all_products:
            df = pd.DataFrame(all_products)
            print("\nSample of scraped products:")
            print(df[['product_name', 'current_price', 'product_size']].head(10))
        
    except Exception as e:
        logger.error(f"Scraping failed: {e}")
        
    finally:
        # Always close the browser
        scraper.close()


if __name__ == "__main__":
    main()
