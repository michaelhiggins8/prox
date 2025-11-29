import os
import time
import json
import re
from decimal import Decimal, InvalidOperation
import pandas as pd
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup

# DB imports
import psycopg2
import psycopg2.extras

# Load environment variables
load_dotenv(override=True)

# ========= SUPABASE/POSTGRES HELPERS =========

def get_db_connection():
    """
    Create and return a database connection using DATABASE_URL from environment.
    Supabase typically requires SSL; ensure your DATABASE_URL contains sslmode=require.
    """
    database_url = os.getenv('DATABASE_URL')
    if not database_url:
        # Fallback (only if you really want a hard-coded default)
        database_url = "postgresql://postgres:$Cville2016$@db.yhyaslxqzwqptknmybqa.supabase.co:5432/postgres?sslmode=require"
    elif "sslmode" not in database_url:
        # Ensure sslmode=require for Supabase if not already present
        sep = "&" if "?" in database_url else "?"
        database_url = f"{database_url}{sep}sslmode=require"

    return psycopg2.connect(database_url)

def insert_items_to_db(records):
    """
    Efficiently bulk insert items into the flyer_deals table.

    Expects each record to be a tuple of:
        (retailer, zip_code, product_name, product_price_numeric)

    Matches:
        INSERT INTO flyer_deals (retailer, zip_code, product_name, product_price)
    """
    if not records:
        print("No records to insert.")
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
        print(f"Inserted {len(records)} rows into flyer_deals.")
    except Exception as e:
        print(f"Failed to insert items to database: {e}")
        raise
    finally:
        conn.close()

def parse_price_to_numeric(price_str):
    """
    Convert price strings like "$2.79", "$11.99", "$8.82/lb", "N/A", "No Sale"
    to a Decimal (or None for non-numeric).
    Picks the first numeric occurrence in the string.
    """
    if not price_str or price_str in ("N/A", "No Sale"):
        return None

    # Find first number like 2.79 or 44.03
    m = re.search(r'\d+(?:\.\d+)?', price_str.replace(',', ''))
    if not m:
        return None

    try:
        return Decimal(m.group(0))
    except InvalidOperation:
        return None

def map_instacart_products_for_db(products, zip_code_str):
    """
    Map the Instacart-parsed product dicts to tuples for flyer_deals insert.

    Instacart product dict has:
        retailer_name, product_name, sale_price, current_price, product_size

    DB expects:
        retailer, zip_code, product_name, product_price (numeric)

    product_price: prefer sale_price if valid else current_price; parsed to Decimal/NULL.
    """
    mapped = []
    for p in products:
        retailer = p.get("retailer_name", "N/A")
        name = p.get("product_name", "N/A")

        # prefer sale price if present
        raw_price = p.get("sale_price")
        if not raw_price or raw_price in ("N/A", "No Sale"):
            raw_price = p.get("current_price")

        price_numeric = parse_price_to_numeric(raw_price)

        image_link = p.get("image_link", None)
        product_size = p.get("product_size", None)
        
        mapped.append((retailer, zip_code_str, name, price_numeric, product_size, image_link))
    return mapped

# ============================ SCRAPER ============================

class InstacartScraper:
    def __init__(self, use_proxy=True):
        """Initialize the scraper with optional proxy support"""
        self.use_proxy = use_proxy
        self.driver = None
        self.wait = None
        
    def setup_driver(self):
        """Set up Chrome driver with Oxylabs proxy if enabled"""
        print("BEFORE SETUP DRIVER")
        chrome_options = webdriver.ChromeOptions()
        print("BEFORE CHROME OPTIONS")
        # Add stealth options to avoid detection
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--start-maximized')  # Open browser in fullscreen
        print("BEFORE IF USE PROXY")
        
        
        
        '''
        if self.use_proxy:
            # Oxylabs residential proxy configuration
            proxy_username = os.getenv('USERNAME')
            proxy_password = os.getenv('PASSWORD')
            proxy_endpoint = 'pr.oxylabs.io:7777'
            print("BEFORE PROXY")
            # Format: http://username:password@endpoint
            proxy = f"http://{proxy_username}:{proxy_password}@{proxy_endpoint}"
            chrome_options.add_argument(f'--proxy-server={proxy}')
        '''

# test block start-------------


        if self.use_proxy:
            import tempfile
            import os as os_module
            
            # Oxylabs residential proxy configuration
            proxy_username = os.getenv('USERNAME')
            proxy_password = os.getenv('PASSWORD')
            proxy_endpoint = 'pr.oxylabs.io:7777'
            print("BEFORE PROXY")
            
            if not proxy_username or not proxy_password:
                raise ValueError("USERNAME and PASSWORD must be set when use_proxy=True")
            
            # Create proxy auth extension
            plugin_dir = tempfile.mkdtemp()
            manifest_file = os_module.path.join(plugin_dir, "manifest.json")
            background_file = os_module.path.join(plugin_dir, "background.js")
            
            with open(manifest_file, 'w') as f:
                f.write("""{
                    "version": "1.0.0",
                    "manifest_version": 2,
                    "name": "Chrome Proxy",
                    "permissions": ["proxy", "tabs", "unlimitedStorage", "storage", "<all_urls>", "webRequest", "webRequestBlocking"],
                    "background": {"scripts": ["background.js"]},
                    "minimum_chrome_version":"22.0.0"
                }""")
            
            with open(background_file, 'w') as f:
                f.write(f"""
                var config = {{
                    mode: "fixed_servers",
                    rules: {{
                        singleProxy: {{
                            scheme: "http",
                            host: "{proxy_endpoint.split(':')[0]}",
                            port: parseInt({proxy_endpoint.split(':')[1]})
                        }}
                    }}
                }};
                chrome.proxy.settings.set({{value: config, scope: "regular"}}, function() {{}});
                chrome.webRequest.onAuthRequired.addListener(
                    function(details) {{
                        return {{
                            authCredentials: {{
                                username: "{proxy_username}",
                                password: "{proxy_password}"
                            }}
                        }};
                    }},
                    {{urls: ["<all_urls>"]}},
                    ["blocking"]
                );
                """)
            
            chrome_options.add_argument(f'--load-extension={plugin_dir}')
# test block end---------------
        
        
        
        
        
        
        
        
        
        print("BEFORE SERVICE")
        # Initialize driver
        service = Service(ChromeDriverManager().install())
        #service = Service(ChromeDriverManager(cache_valid_range=1).install())
        print("AFTER SERVICE")
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        print("AFTER DRIVER")
        self.wait = WebDriverWait(self.driver, 20)
        print("AFTER WAIT")
        # Add stealth JavaScript
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
    def search_and_set_location(self, product_query, zip_code):
        """Execute the exact flow you documented"""
        try:
            # Go to Instacart
            print("Opening Instacart...")
            self.driver.get("https://www.instacart.com")
            time.sleep(3)
            
            # STEP 1: Insert product name in search bar
            print(f"Searching for: {product_query}")
            search_box = self.wait.until(
                EC.presence_of_element_located((By.ID, "search-bar-input"))
            )
            search_box.clear()
            search_box.send_keys(product_query)
            
            # STEP 2: Click Enter
            search_box.send_keys(Keys.RETURN)
            
            # STEP 3: Wait 5 seconds
            print("Waiting for results to load...")
            time.sleep(5)
            
            # STEP 4: Click on current location (the span with class e-1kp9pem)
            print(f"Clicking on location to change it...")
            try:
                location_span = self.wait.until(
                    EC.element_to_be_clickable((By.CLASS_NAME, "e-1kp9pem"))
                )
                location_span.click()
            except:
                # Try alternative selector if class name changes
                location_span = self.wait.until(
                    EC.element_to_be_clickable((By.XPATH, "//span[contains(text(), '900') or contains(text(), 'Address')]"))
                )
                location_span.click()
            
            # STEP 5: Wait 3 seconds
            time.sleep(3)
            
            # STEP 6: Insert search zip code
            print(f"Entering zip code: {zip_code}")
            address_input = self.wait.until(
                EC.presence_of_element_located((By.ID, "streetAddress"))
            )
            address_input.clear()
            address_input.send_keys(zip_code)
            
            # STEP 7: Wait 3 seconds for suggestions to appear
            time.sleep(3)
            
            # STEP 8: Select the first address suggestion
            print("Selecting first address suggestion...")
            first_suggestion = self.wait.until(
                EC.element_to_be_clickable((By.ID, "address-suggestion-list_0"))
            )
            first_suggestion.click()
            
            # STEP 9: Click Save Address button
            print("Saving address...")
            save_button = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//button[@type='submit' and contains(@class, 'e-npapt1')]"))
            )
            save_button.click()
            
            # STEP 10: Wait 5 seconds for page to reload with new location
            print("Waiting for results to update...")
            time.sleep(5)

            # STEP 11: Scroll to bottom to load all lazy-loaded content
            print("Scrolling to bottom to load all products...")
            self.scroll_to_bottom()
            
            print("Location set and results loaded!")
            
        except Exception as e:
            print(f"Error in search and location setup: {e}")
            # Try to take a screenshot for debugging
            self.driver.save_screenshot("error_screenshot.png")
            raise e

    def scroll_to_bottom(self):
        """Scroll to the bottom of the page to load all lazy-loaded content"""
        try:
            # Get initial scroll height
            last_height = self.driver.execute_script("return document.body.scrollHeight")

            while True:
                # Scroll to bottom
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")

                # Wait for content to load
                time.sleep(2)

                # Calculate new scroll height and compare with last scroll height
                new_height = self.driver.execute_script("return document.body.scrollHeight")

                # If heights are the same, we've reached the bottom
                if new_height == last_height:
                    break

                last_height = new_height

        except Exception as e:
            print(f"Error during scrolling: {e}")
    
    def scrape_page_html(self):
        """Step 11: Scrape the entire HTML of the final page"""
        try:
            print("Scraping page HTML...")
            html_source = self.driver.page_source
            return html_source
        except Exception as e:
            print(f"Error scraping HTML: {e}")
            return None
    
    def parse_products_from_html(self, html_source):
        """Parse product data from the scraped HTML with exact selectors"""
        products = []
        soup = BeautifulSoup(html_source, 'html.parser')
        
        # Find all product card links
        product_links = soup.find_all('a', class_='e-nn60uq')
        
        print(f"Found {len(product_links)} product cards")
        
        for card in product_links:
            try:
                product = {}
                
                # Extract Retailer Name from href
                href = card.get('href', '')
                if 'retailerSlug=' in href:
                    retailer = href.split('retailerSlug=')[1].split('&')[0]
                else:
                    # Alternative: extract from URL path
                    if '?' in href:
                        retailer = href.split('?')[0].split('-')[-1] if '-' in href else 'N/A'
                    else:
                        retailer = 'N/A'
                product['retailer_name'] = retailer
                
                # Extract Product Name
                name_elem = card.find('div', class_='e-xahufp')
                if not name_elem:
                    # Try alternative selector
                    name_elem = card.find('div', class_='e-soib89')
                    if name_elem:
                        name_elem = name_elem.find(['div', 'span'])
                product['product_name'] = name_elem.get_text(strip=True) if name_elem else 'N/A'
                
                # Extract Sale Price (the displayed/current price)
                sale_price_container = card.find('span', class_='e-gx2pr0')
                if sale_price_container:
                    # Combine the dollar sign and numbers
                    price_parts = []
                    dollar_sign = sale_price_container.find('span', class_='e-p745l')
                    if dollar_sign:
                        price_parts.append(dollar_sign.get_text(strip=True))
                    whole_number = sale_price_container.find('span', class_='e-1qkvt8e')
                    if whole_number:
                        price_parts.append(whole_number.get_text(strip=True))
                    cents = sale_price_container.find_all('span', class_='e-p745l')
                    if len(cents) > 1:  # Second instance is cents
                        price_parts.append(cents[1].get_text(strip=True))
                    
                    if price_parts:
                        sale_price = ''.join(price_parts)
                        if not sale_price.startswith('$'):
                            sale_price = '$' + sale_price
                        # Format as $X.XX
                        if '.' not in sale_price and len(sale_price.replace('$', '')) > 2:
                            # Insert decimal point before last 2 digits
                            clean_price = sale_price.replace('$', '')
                            sale_price = f"${clean_price[:-2]}.{clean_price[-2:]}"
                        product['sale_price'] = sale_price
                    else:
                        product['sale_price'] = 'N/A'
                else:
                    # No sale, use regular price
                    product['sale_price'] = 'N/A'
                
                # Extract Current/Regular Price
                reg_price_elem = card.find('p', class_='e-vn9fl5')
                if reg_price_elem:
                    reg_price_text = reg_price_elem.get_text(strip=True)
                    # Extract price from "reg. $4.99" format
                    if '$' in reg_price_text:
                        product['current_price'] = reg_price_text.split('$')[1] if '$' in reg_price_text else reg_price_text
                        product['current_price'] = '$' + product['current_price']
                    else:
                        product['current_price'] = reg_price_text
                else:
                    # If no regular price shown, it means the displayed price IS the regular price
                    product['current_price'] = product.get('sale_price', 'N/A')
                    product['sale_price'] = 'No Sale'
                
                # Extract Product Size
                size_elem = card.find('div', class_='e-cauxk8')
                product['product_size'] = size_elem.get_text(strip=True) if size_elem else 'N/A'
                
                # Extract Image Link (Highest Quality Version)
                image_elem = card.find('img', {'data-testid': 'item-card-image'})
                if image_elem:
                    srcset = image_elem.get('srcset', '')
                    if srcset:
                        # Parse srcset more carefully
                        # Look for the 788x788 URL (highest quality)
                        if '788x788' in srcset:
                            # Find the 788x788 URL
                            parts = srcset.split('788x788')
                            if len(parts) >= 2:
                                # Get the URL that comes after "788x788/"
                                url_suffix = parts[1].split(' ')[0]
                                url_part = 'https://www.instacart.com/image-server/788x788' + url_suffix
                                product['image_link'] = url_part.strip()
                            else:
                                # Fallback to first URL
                                product['image_link'] = srcset.split(' ')[0]
                        else:
                            # Just get the first URL if no 788x788 available
                            product['image_link'] = srcset.split(' ')[0]
                    else:
                        # Fallback to src attribute
                        product['image_link'] = image_elem.get('src', 'N/A')
                else:
                    product['image_link'] = 'N/A'

                # Only add product if we got at least the name
                if product.get('product_name') and product['product_name'] != 'N/A':
                    products.append(product)
                
            except Exception as e:
                print(f"Error parsing product card: {e}")
                continue
        
        return products

    def scrape(self, product_query, zip_code):
        """Main scraping function following the exact flow"""
        print("BEFORE TRY")
        try:
            print("BEFORE SETUP DRIVER")
            # Setup driver
            self.setup_driver()
            print("AFTER SETUP DRIVER")
            # Execute the documented flow
            self.search_and_set_location(product_query, zip_code)
            print("AFTER SEARCH AND SET LOCATION")
            # Scrape the HTML
            html_source = self.scrape_page_html()
            print("AFTER SCRAPE PAGE HTML")
            if html_source:
                print("AFTER HTML SOURCE")
                # Save raw HTML for inspection
                with open(f'instacart_raw_{product_query.replace(" ", "_")}_{zip_code}.html', 'w', encoding='utf-8') as f:
                    f.write(html_source)
                print(f"Raw HTML saved to instacart_raw_{product_query.replace(' ', '_')}_{zip_code}.html")
                print("AFTER RAW HTML SAVED")
                # Parse products
                products = self.parse_products_from_html(html_source)
                print("AFTER PARSE PRODUCTS FROM HTML")
                return products
            else:
                print("NO PRODUCTS FOUND")
                return []
            
        except Exception as e:
            print(f"Scraping error: {e}")
            return []
        
        finally:
            if self.driver:
                self.driver.quit()
    
    def save_to_csv(self, products, filename='products.csv'):
        """Save products to CSV with all columns explicitly"""
        if products:
            # Ensure all products have all fields
            columns = ['retailer_name', 'product_name', 'current_price', 'sale_price', 'product_size', 'image_link']
            
            # Fill in missing fields with 'N/A'
            for product in products:
                for col in columns:
                    if col not in product:
                        product[col] = 'N/A'
            
            df = pd.DataFrame(products, columns=columns)
            df.to_csv(filename, index=False)
            print(f"Saved {len(products)} products to {filename}")
            print(f"Columns in CSV: {list(df.columns)}")
        else:
            print("No products to save")


'''
# ============================ MAIN ============================


if __name__ == "__main__":
    # Initialize scraper
    scraper = InstacartScraper(use_proxy=False)  # Set True only if your Oxylabs creds are set
    
    # Your search parameters
    product_query = "Greek Yogurt"  # What to search for
    zip_code = "12121 W Olympic Blvd Los Angeles, CA 90064"  # Santa Monica (will auto-suggest)
    
    print("=" * 50)
    print("Starting Instacart Scraper")
    print(f"Product: {product_query}")
    print(f"ZIP Code: {zip_code}")
    print("=" * 50)
    
    # Scrape products
    products = scraper.scrape(product_query, zip_code)
    
    # Display results
    if products:
        print(f"\nFound {len(products)} products:")
        for i, product in enumerate(products[:20], 1):  # Show first 20 in console
            print(f"\n{i}. {product.get('product_name', 'N/A')}")
            print(f"   Current: {product.get('current_price', 'N/A')}")
            print(f"   Sale:    {product.get('sale_price', 'N/A')}")
            print(f"   Store:   {product.get('retailer_name', 'N/A')}")
            print(f"   Size:    {product.get('product_size', 'N/A')}")
            print(f"   Image: {product.get('image_link', 'N/A')[:50]}...")  # Show first 50 chars

        # Insert into Supabase (no ZIP normalization; uses the zip_code string as-is)
        # Extract just the ZIP from any address string
        zip_only = re.search(r'\b\d{5}\b', zip_code)
        zip_code = zip_only.group(0) if zip_only else zip_code
        rows = map_instacart_products_for_db(products, zip_code_str=zip_code)
        insert_items_to_db(rows)

        # If you still want a CSV for debugging, uncomment:
        # scraper.save_to_csv(products, f"instacart_{product_query.replace(' ', '_')}_{zip_code}.csv")
    else:
        print("\nNo products found - check the saved HTML file to inspect the page structure")



'''




def run_instacart_scraper(product_query, address, use_proxy=False, save_to_db=False, save_csv=False, max_display=20):
    """
    Run the Instacart scraper with the given parameters.

    Args:
        product_query (str): The product to search for
        address (str): The address to search in
        use_proxy (bool): Whether to use proxy (requires OXYLABS credentials)
        save_to_db (bool): Whether to save results to database
        save_csv (bool): Whether to save results to CSV file
        max_display (int): Maximum number of products to display in console

    Returns:
        list: List of scraped product dictionaries
    """
    # Initialize scraper
    scraper = InstacartScraper(use_proxy=use_proxy)

    print("=" * 50)
    print("Starting Instacart Scraper")
    print(f"Product: {product_query}")
    print(f"Address: {address}")
    print("=" * 50)

    # Scrape products
    products = scraper.scrape(product_query, address)

    # Display results
    if products:
        print(f"\nFound {len(products)} products:")
        for i, product in enumerate(products[:max_display], 1):  # Show first max_display in console
            print(f"\n{i}. {product.get('product_name', 'N/A')}")
            print(f"   Current: {product.get('current_price', 'N/A')}")
            print(f"   Sale:    {product.get('sale_price', 'N/A')}")
            print(f"   Store:   {product.get('retailer_name', 'N/A')}")
            print(f"   Size:    {product.get('product_size', 'N/A')}")

        if save_to_db:
            # Insert into Supabase (no address normalization; uses the address string as-is)
            # Extract just the ZIP from any address string for backward compatibility
            zip_only = re.search(r'\b\d{5}\b', address)
            address_clean = zip_only.group(0) if zip_only else address
            rows = map_instacart_products_for_db(products, zip_code_str=address_clean)
            print("ROWS-----------------------------")
            print(rows)
            print("ROWS-----------------------------")

            print(f"Prepared {len(rows)} rows for database insertion")
            insert_items_to_db(rows)

        if save_csv:
            # Save to CSV for debugging/analysis
            filename = f"instacart_{product_query.replace(' ', '_')}_{address.replace(' ', '_').replace(',', '')}.csv"
            scraper.save_to_csv(products, filename)
    else:
        print("\nNo products found - check the saved HTML file to inspect the page structure")

    return products


# ============================ MAIN ============================

if __name__ == "__main__":
    # Example usage
    products = run_instacart_scraper(
        product_query="bread",
        address="1637 Virginia Avenue, Charlottesville, VA 22903",
        use_proxy=False,  # Set True only if your Oxylabs creds are set
        save_to_db=False,  # Set True to save to database
        save_csv=False    # Set True to save CSV file
    )
