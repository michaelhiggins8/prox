"""
Trader Joe's Scraper - Usage Examples
Demonstrates various ways to use the scraper
"""

import os
import time
import json
import pandas as pd
from datetime import datetime
from typing import List
from dotenv import load_dotenv
import logging

# Load environment variables from parent directory
import pathlib
parent_env = pathlib.Path(__file__).parent.parent / '.env'
load_dotenv(parent_env)

# Import the scraper modules
from traderjoes_scraper import TraderJoesScraper
from database_integration import TraderJoesScraperWithDB, DatabaseManager

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def example_basic_scraping():
    """Example 1: Basic scraping without database"""
    print("\n" + "="*60)
    print("EXAMPLE 1: Basic Scraping")
    print("="*60)
    
    # Initialize scraper
    scraper = TraderJoesScraper(use_proxy=True, headless=False)
    
    try:
        # Scrape milk products in Lake Zurich
        products = scraper.scrape(zip_code="60047", search_query="milk")
        
        # Display results
        if products:
            print(f"\nFound {len(products)} products:")
            for i, product in enumerate(products[:5], 1):  # Show first 5
                print(f"\n{i}. {product['product_name']}")
                print(f"   Price: {product['current_price']}")
                print(f"   Size: {product['product_size']}")
        
        # Save to CSV
        scraper.save_to_csv(products, "tj_milk_products.csv")
        
    finally:
        scraper.close()


def example_multiple_searches():
    """Example 2: Multiple product searches with rotation"""
    print("\n" + "="*60)
    print("EXAMPLE 2: Multiple Product Searches")
    print("="*60)
    
    # Configuration
    ZIP_CODE = "60047"
    PRODUCTS = ["milk", "eggs", "bread", "cheese", "yogurt"]
    
    scraper = TraderJoesScraper(use_proxy=True, headless=False)
    all_results = []
    
    try:
        for product in PRODUCTS:
            print(f"\nSearching for: {product}")
            products = scraper.scrape(ZIP_CODE, product)
            
            # Add search metadata
            for p in products:
                p['search_term'] = product
                p['zip_code'] = ZIP_CODE
            
            all_results.extend(products)
            print(f"  Found {len(products)} items")
            
            # Respectful delay between searches
            if product != PRODUCTS[-1]:
                time.sleep(5)
        
        # Save combined results
        if all_results:
            df = pd.DataFrame(all_results)
            filename = f"tj_multiple_products_{datetime.now():%Y%m%d_%H%M%S}.csv"
            df.to_csv(filename, index=False)
            print(f"\nSaved {len(all_results)} total products to {filename}")
            
            # Show summary by search term
            print("\nSummary by product:")
            summary = df.groupby('search_term').agg({
                'product_name': 'count',
                'current_price': lambda x: x.str.replace('$', '').astype(float).mean()
            }).rename(columns={'product_name': 'count', 'current_price': 'avg_price'})
            print(summary)
    
    finally:
        scraper.close()


def example_multiple_locations():
    """Example 3: Compare prices across different locations"""
    print("\n" + "="*60)
    print("EXAMPLE 3: Multi-Location Price Comparison")
    print("="*60)
    
    # Different ZIP codes to compare
    LOCATIONS = {
        "60047": "Lake Zurich, IL",
        "10013": "New York, NY",
        "90210": "Beverly Hills, CA"
    }
    PRODUCT = "organic milk"
    
    comparison_data = []
    
    for zip_code, location_name in LOCATIONS.items():
        print(f"\nScraping {location_name} (ZIP: {zip_code})")
        
        scraper = TraderJoesScraper(use_proxy=True, headless=False)
        
        try:
            products = scraper.scrape(zip_code, PRODUCT)
            
            for product in products:
                product['location'] = location_name
                product['zip_code'] = zip_code
            
            comparison_data.extend(products)
            print(f"  Found {len(products)} products")
            
        finally:
            scraper.close()
            time.sleep(5)  # Delay between locations
    
    # Analyze price differences
    if comparison_data:
        df = pd.DataFrame(comparison_data)
        filename = f"tj_location_comparison_{datetime.now():%Y%m%d_%H%M%S}.csv"
        df.to_csv(filename, index=False)
        
        print(f"\nPrice comparison saved to {filename}")
        
        # Show price variations
        if not df.empty:
            price_summary = df.groupby(['location', 'product_name'])['current_price'].first().unstack()
            print("\nPrice Comparison Matrix:")
            print(price_summary)


def example_with_database():
    """Example 4: Scraping with database storage"""
    print("\n" + "="*60)
    print("EXAMPLE 4: Database Integration")
    print("="*60)
    
    # Initialize scraper with database
    scraper_db = TraderJoesScraperWithDB(
        use_proxy=True,
        headless=False,
        use_database=True
    )
    
    # Scrape and save to database
    results = scraper_db.scrape_and_save(
        zip_code="60047",
        search_queries=["milk", "eggs", "bread"]
    )
    
    print(f"\nScraping Results:")
    print(f"  Total products: {results['total_products']}")
    print(f"  Queries processed: {results['queries_processed']}")
    print(f"  CSV file: {results['csv_file']}")
    print(f"  Database saved: {results['database_saved']}")
    
    # Query from database
    if results['database_saved']:
        db = DatabaseManager()
        
        # Get recent products
        recent = db.get_products(limit=10)
        print(f"\nRecent products in database: {len(recent)}")
        
        # Get price history for a specific product
        if results['products']:
            product_name = results['products'][0]['product_name']
            history = db.get_price_history(product_name)
            print(f"Price history for '{product_name}': {len(history)} records")


def example_monitoring_script():
    """Example 5: Continuous price monitoring"""
    print("\n" + "="*60)
    print("EXAMPLE 5: Price Monitoring Script")
    print("="*60)
    
    # Configuration
    ZIP_CODE = "60047"
    PRODUCTS_TO_MONITOR = ["organic milk", "eggs", "bread"]
    CHECK_INTERVAL_HOURS = 24  # Check once per day
    
    print(f"Monitoring products: {PRODUCTS_TO_MONITOR}")
    print(f"Location: ZIP {ZIP_CODE}")
    print(f"Check interval: {CHECK_INTERVAL_HOURS} hours")
    print("\nPress Ctrl+C to stop monitoring\n")
    
    db = DatabaseManager() if SUPABASE_AVAILABLE else None
    
    try:
        while True:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            print(f"\n[{timestamp}] Starting price check...")
            
            scraper = TraderJoesScraper(use_proxy=True, headless=True)  # Headless for monitoring
            
            try:
                for product in PRODUCTS_TO_MONITOR:
                    products = scraper.scrape(ZIP_CODE, product)
                    
                    if products and db:
                        # Save to database for historical tracking
                        db.insert_products(products, ZIP_CODE, product)
                        
                        # Check for price changes
                        for p in products:
                            history = db.get_price_history(p['product_name'], ZIP_CODE)
                            if len(history) > 1:
                                current_price = p['current_price']
                                previous_price = history[1].get('current_price', 'N/A')
                                
                                if current_price != previous_price:
                                    print(f"  PRICE CHANGE: {p['product_name']}")
                                    print(f"    Previous: {previous_price}")
                                    print(f"    Current: {current_price}")
                    
                    time.sleep(10)  # Delay between products
                
            finally:
                scraper.close()
            
            # Wait for next check
            print(f"\nNext check in {CHECK_INTERVAL_HOURS} hours...")
            time.sleep(CHECK_INTERVAL_HOURS * 3600)
            
    except KeyboardInterrupt:
        print("\nMonitoring stopped by user")


def example_batch_processing():
    """Example 6: Batch processing with error handling"""
    print("\n" + "="*60)
    print("EXAMPLE 6: Batch Processing with Error Handling")
    print("="*60)
    
    # Batch configuration
    batch_config = [
        {"zip": "60047", "products": ["milk", "eggs", "bread"]},
        {"zip": "10013", "products": ["cheese", "yogurt"]},
        {"zip": "90210", "products": ["wine", "coffee"]}
    ]
    
    results_summary = []
    
    for config in batch_config:
        zip_code = config['zip']
        products_to_search = config['products']
        
        print(f"\nProcessing batch for ZIP {zip_code}")
        print(f"  Products: {', '.join(products_to_search)}")
        
        scraper = TraderJoesScraper(use_proxy=True, headless=False)
        batch_results = []
        
        try:
            for product in products_to_search:
                try:
                    products = scraper.scrape(zip_code, product)
                    batch_results.extend(products)
                    print(f"    ✓ {product}: {len(products)} items")
                except Exception as e:
                    print(f"    ✗ {product}: Error - {e}")
                
                time.sleep(3)  # Delay between searches
            
            # Save batch results
            if batch_results:
                filename = f"tj_batch_{zip_code}_{datetime.now():%Y%m%d_%H%M%S}.csv"
                df = pd.DataFrame(batch_results)
                df.to_csv(filename, index=False)
                
                results_summary.append({
                    'zip_code': zip_code,
                    'total_products': len(batch_results),
                    'file': filename
                })
        
        except Exception as e:
            print(f"  Batch failed: {e}")
        
        finally:
            scraper.close()
            time.sleep(5)  # Delay between batches
    
    # Print summary
    print("\n" + "="*40)
    print("BATCH PROCESSING SUMMARY")
    print("="*40)
    for summary in results_summary:
        print(f"ZIP {summary['zip_code']}: {summary['total_products']} products -> {summary['file']}")


def main():
    """Main function to run examples"""
    print("\n" + "="*60)
    print("TRADER JOE'S SCRAPER - USAGE EXAMPLES")
    print("="*60)
    
    examples = {
        "1": ("Basic Scraping", example_basic_scraping),
        "2": ("Multiple Product Searches", example_multiple_searches),
        "3": ("Multi-Location Comparison", example_multiple_locations),
        "4": ("Database Integration", example_with_database),
        "5": ("Price Monitoring", example_monitoring_script),
        "6": ("Batch Processing", example_batch_processing)
    }
    
    print("\nAvailable Examples:")
    for key, (name, _) in examples.items():
        print(f"  {key}. {name}")
    
    choice = input("\nSelect example to run (1-6) or 'all' for all examples: ").strip()
    
    if choice == 'all':
        for key in ["1", "2", "3", "4", "6"]:  # Skip monitoring (5) for 'all'
            name, func = examples[key]
            func()
            time.sleep(2)
    elif choice in examples:
        name, func = examples[choice]
        func()
    else:
        print("Invalid choice. Please run the script again.")


if __name__ == "__main__":
    # Check for required dependencies
    try:
        from supabase import create_client
        SUPABASE_AVAILABLE = True
    except ImportError:
        SUPABASE_AVAILABLE = False
        print("Note: Supabase not installed. Database features will be disabled.")
    
    main()
