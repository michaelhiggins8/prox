"""
Quick Start Script for Trader Joe's Scraper
Run this to immediately test the scraper with default settings
"""

import os
import sys
from datetime import datetime
import pathlib

def check_dependencies():
    """Check if required packages are installed"""
    required = ['selenium', 'pandas', 'dotenv', 'webdriver_manager']
    missing = []
    
    for package in required:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing.append(package)
    
    if missing:
        print("❌ Missing required packages:")
        for pkg in missing:
            print(f"   - {pkg}")
        print("\n📦 Install them with:")
        print(f"   pip install {' '.join(missing)}")
        return False
    
    print("✅ All required packages installed")
    return True

def check_env_file():
    """Check if .env file exists and has credentials in parent directory"""
    # Get parent directory .env path
    parent_env = pathlib.Path(__file__).parent.parent / '.env'
    
    if not os.path.exists(parent_env):
        print("\n❌ No .env file found in parent directory")
        print(f"Creating .env file at {parent_env}...")
        
        # Create basic .env file
        with open(parent_env, 'w') as f:
            f.write("# Trader Joe's Scraper Configuration\n\n")
            f.write("# Oxylabs Proxy Credentials (optional)\n")
            f.write("USERNAME=\n")
            f.write("PASSWORD=\n\n")
            f.write("# Settings\n")
            f.write("USE_PROXY=False\n")
            f.write("HEADLESS_MODE=False\n")
            f.write("DEFAULT_ZIP_CODE=60047\n")
        
        print("✅ Created .env file in parent directory")
        print("⚠️  Add your Oxylabs credentials to use proxy (optional)")
    else:
        print(f"✅ .env file exists at {parent_env}")
    
    return True

def quick_test():
    """Run a quick test of the scraper"""
    print("\n" + "="*60)
    print("TRADER JOE'S SCRAPER - QUICK TEST")
    print("="*60)
    
    # Import after dependency check
    try:
        from traderjoes_scraper import TraderJoesScraper
        import pandas as pd
    except ImportError as e:
        print(f"❌ Error importing modules: {e}")
        return
    
    # Test configuration
    TEST_ZIP = "60047"  # Lake Zurich, IL
    TEST_PRODUCT = "milk"
    USE_PROXY = False  # Start without proxy for testing
    
    print(f"\n📍 Location: ZIP {TEST_ZIP}")
    print(f"🔍 Searching for: {TEST_PRODUCT}")
    print(f"🔒 Proxy: {'Enabled' if USE_PROXY else 'Disabled'}")
    print("\n🚀 Starting scraper...\n")
    
    # Initialize scraper
    scraper = TraderJoesScraper(use_proxy=USE_PROXY, headless=False)
    
    try:
        # Run the scraper
        products = scraper.scrape(TEST_ZIP, TEST_PRODUCT)
        
        if products:
            print(f"\n✅ SUCCESS! Found {len(products)} products")
            print("\n📊 Sample Results:")
            print("-" * 50)
            
            # Display first 3 products
            for i, product in enumerate(products[:3], 1):
                print(f"\n{i}. {product['product_name']}")
                print(f"   Price: {product['current_price']}")
                print(f"   Size: {product['product_size']}")
                if product.get('image_link') and product['image_link'] != 'N/A':
                    print(f"   Image: {product['image_link'][:50]}...")
            
            # Save to CSV
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"tj_quick_test_{timestamp}.csv"
            
            df = pd.DataFrame(products)
            df.to_csv(filename, index=False)
            
            print(f"\n💾 Results saved to: {filename}")
            
            # Summary statistics
            print("\n📈 Summary:")
            print(f"   Total products: {len(products)}")
            print(f"   Products with prices: {sum(1 for p in products if p['current_price'] != 'N/A')}")
            print(f"   Products with images: {sum(1 for p in products if p.get('image_link') and p['image_link'] != 'N/A')}")
            
        else:
            print("\n⚠️  No products found. The website structure may have changed.")
        
    except Exception as e:
        print(f"\n❌ Error during scraping: {e}")
        print("\n🔍 Troubleshooting tips:")
        print("   1. Check your internet connection")
        print("   2. Try running without proxy first")
        print("   3. Make sure Chrome is up to date")
        print("   4. Check the logs for more details")
        
    finally:
        scraper.close()
        print("\n✅ Browser closed")

def main():
    """Main function"""
    print("\n🔧 TRADER JOE'S SCRAPER - SETUP & QUICK START")
    print("="*50)
    
    # Step 1: Check dependencies
    print("\n📋 Step 1: Checking dependencies...")
    if not check_dependencies():
        print("\n⚠️  Please install missing packages and run again.")
        sys.exit(1)
    
    # Step 2: Check .env file
    print("\n📋 Step 2: Checking configuration...")
    check_env_file()
    
    # Step 3: Ask user if they want to run test
    print("\n" + "="*50)
    response = input("\n🎯 Ready to run a quick test? (y/n): ").strip().lower()
    
    if response == 'y':
        quick_test()
    else:
        print("\n📚 Next steps:")
        parent_env = pathlib.Path(__file__).parent.parent / '.env'
        print(f"   1. Edit .env file at {parent_env} to add Oxylabs credentials (optional)")
        print("   2. Run: python traderjoes_scraper.py")
        print("   3. Or run: python usage_examples.py")
        print("\n✨ Happy scraping!")

if __name__ == "__main__":
    main()
