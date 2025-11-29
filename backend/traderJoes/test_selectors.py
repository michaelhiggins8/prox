"""
Selector Testing Script for Trader Joe's Website
Use this to verify that the CSS selectors match the current website structure
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time

def test_selectors():
    """Test each selector used in the scraper"""
    
    print("\n" + "="*60)
    print("TRADER JOE'S SELECTOR TESTING")
    print("="*60)
    
    # Selectors to test (based on your provided inspection data)
    SELECTORS = {
        "Location Button": "div.Store_store__text__3olPG a",
        "Search Field": "input.SearchField_searchField__inputText__2IH6E",
        "Set Store Button": "button.StoreCard_storeCard__button__107dZ",
        "Close Modal": "div.SearchField_searchField__closeIcon__NySsL",
        "Search Button": "button.Search_action__2LXEg",
        "All Products Button": "button.SearchResults_searchResults__sectionButton__2pbDw",
        "Product Title": "a.SearchResultCard_searchResultCard__titleLink__2nz6x",
        "Product Price": "span.ProductPrice_productPrice__price__3-50j",
        "Product Size": "span.ProductPrice_productPrice__unit__2jvkA",
        "Product Image": "article[class*='SearchResultCard'] img",
        "Page Title": "title"
    }
    
    # Initialize driver
    print("\n🚀 Starting browser...")
    options = webdriver.ChromeOptions()
    options.add_argument('--disable-blink-features=AutomationControlled')
    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 10)
    
    results = {}
    
    try:
        # Navigate to homepage
        print(f"📍 Navigating to https://www.traderjoes.com/home")
        driver.get("https://www.traderjoes.com/home")
        time.sleep(3)
        
        # Test each selector
        for name, selector in SELECTORS.items():
            try:
                if name == "Page Title":
                    element = driver.find_element(By.TAG_NAME, "title")
                    results[name] = "✅ Found"
                else:
                    element = wait.until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                    )
                    results[name] = "✅ Found"
                    
                    # Try to get some info about the element
                    if element.text:
                        results[name] += f" - Text: '{element.text[:30]}...'"
                    elif element.get_attribute('placeholder'):
                        results[name] += f" - Placeholder: '{element.get_attribute('placeholder')}'"
                        
            except TimeoutException:
                results[name] = "❌ Not found (timeout)"
            except NoSuchElementException:
                results[name] = "❌ Not found"
            except Exception as e:
                results[name] = f"⚠️  Error: {str(e)[:50]}"
        
        # Print results
        print("\n" + "="*60)
        print("SELECTOR TEST RESULTS")
        print("="*60)
        
        for name, result in results.items():
            print(f"\n{name}:")
            print(f"  Selector: {SELECTORS[name]}")
            print(f"  Result: {result}")
        
        # Summary
        passed = sum(1 for r in results.values() if "✅" in r)
        failed = sum(1 for r in results.values() if "❌" in r)
        
        print("\n" + "="*60)
        print("SUMMARY")
        print("="*60)
        print(f"✅ Passed: {passed}/{len(SELECTORS)}")
        print(f"❌ Failed: {failed}/{len(SELECTORS)}")
        
        if failed > 0:
            print("\n⚠️  Some selectors failed. The website structure may have changed.")
            print("   You may need to update the selectors in traderjoes_scraper.py")
        else:
            print("\n✨ All selectors working! The scraper should work correctly.")
        
        # Interactive testing
        print("\n" + "="*60)
        response = input("\nWould you like to test the search flow interactively? (y/n): ").strip().lower()
        
        if response == 'y':
            test_search_flow(driver, wait)
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        
    finally:
        print("\n🔚 Closing browser...")
        driver.quit()


def test_search_flow(driver, wait):
    """Test the actual search flow"""
    print("\n" + "="*60)
    print("TESTING SEARCH FLOW")
    print("="*60)
    
    try:
        # Get user input
        zip_code = input("Enter ZIP code (default: 60047): ").strip() or "60047"
        search_query = input("Enter product to search (default: milk): ").strip() or "milk"
        
        print(f"\n🔍 Testing with ZIP: {zip_code}, Product: {search_query}")
        
        # Step 1: Click location
        print("\n1️⃣ Setting location...")
        location_button = wait.until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "div.Store_store__text__3olPG a"))
        )
        location_button.click()
        time.sleep(2)
        
        # Step 2: Enter ZIP
        print("2️⃣ Entering ZIP code...")
        search_field = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "input.SearchField_searchField__inputText__2IH6E"))
        )
        search_field.clear()
        search_field.send_keys(zip_code)
        search_field.send_keys("\n")
        time.sleep(3)
        
        # Step 3: Set store
        print("3️⃣ Setting store...")
        try:
            set_button = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "button.StoreCard_storeCard__button__107dZ"))
            )
            set_button.click()
            print("   ✅ Store set")
        except:
            print("   ⚠️  Could not find store button")
        
        time.sleep(2)
        
        # Step 4: Close modal
        print("4️⃣ Closing location modal...")
        try:
            close_button = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "div.SearchField_searchField__closeIcon__NySsL"))
            )
            close_button.click()
            print("   ✅ Modal closed")
        except:
            print("   ⚠️  Could not close modal")
        
        time.sleep(2)
        
        # Step 5: Open search
        print("5️⃣ Opening search...")
        search_button = wait.until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "button.Search_action__2LXEg"))
        )
        search_button.click()
        time.sleep(2)
        
        # Step 6: Enter search query
        print(f"6️⃣ Searching for '{search_query}'...")
        search_input = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "input.SearchField_searchField__inputText__2IH6E"))
        )
        search_input.clear()
        search_input.send_keys(search_query)
        search_input.send_keys("\n")
        time.sleep(3)
        
        # Step 7: Click All Products
        print("7️⃣ Clicking 'All Products'...")
        try:
            all_products = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "button.SearchResults_searchResults__sectionButton__2pbDw"))
            )
            if "All Products" in all_products.text:
                all_products.click()
                print("   ✅ Clicked 'All Products'")
        except:
            print("   ⚠️  'All Products' button not found")
        
        time.sleep(5)
        
        # Step 8: Check for results
        print("8️⃣ Checking for product results...")
        try:
            products = driver.find_elements(By.CSS_SELECTOR, "a.SearchResultCard_searchResultCard__titleLink__2nz6x")
            print(f"   ✅ Found {len(products)} products!")
            
            if products:
                print("\n   Sample products found:")
                for i, product in enumerate(products[:3], 1):
                    print(f"   {i}. {product.text}")
        except:
            print("   ❌ No products found")
        
        print("\n✅ Search flow test complete!")
        
    except Exception as e:
        print(f"\n❌ Search flow failed: {e}")


if __name__ == "__main__":
    test_selectors()
