# 📋 Known Parsing Edge Cases & Fixes

This document catalogs known issues encountered during Instacart scraping and recommended solutions for future iterations.

---

## 🔴 Critical Edge Cases

### 1. **CSS Class Name Changes**

**Issue:** Instacart periodically updates CSS class names, breaking selectors.

**Symptoms:**
- `ElementNotFound` exceptions in parsing
- Products not being extracted
- Prices or names coming back as "N/A"

**Current Selectors (Last Updated):**
```python
# These may change when Instacart updates their UI
product_links = soup.find_all('a', class_='e-nn60uq')           # Product cards
name_elem = card.find('div', class_='e-xahufp')                 # Product name (primary)
name_elem = card.find('div', class_='e-soib89')                 # Product name (fallback)
sale_price_container = card.find('span', class_='e-gx2pr0')     # Sale price
dollar_sign = sale_price_container.find('span', class_='e-p745l')  # Dollar sign
whole_number = sale_price_container.find('span', class_='e-1qkvt8e') # Whole dollars
reg_price_elem = card.find('p', class_='e-vn9fl5')              # Regular price
size_elem = card.find('div', class_='e-cauxk8')                 # Product size
image_elem = card.find('img', {'data-testid': 'item-card-image'}) # Product image
```

**Fix for Future:**

1. **Save raw HTML** - Already implemented, saved as `instacart_raw_<query>_<address>.html`
2. **Inspect saved HTML** - Open the HTML file in a browser and use DevTools to find new selectors
3. **Update class names** in `parse_products_from_html()` method
4. **Test update** - Run scraper again to verify new selectors work
5. **Commit changes** - Push updated selector code to repository

**Example: Updating a Selector**

If `e-nn60uq` class changes, find the new class:
```html
<!-- Old HTML structure -->
<a class="e-nn60uq" href="...">Product</a>

<!-- New HTML structure (hypothetical) -->
<a class="product-link-v2" href="...">Product</a>
```

Update the code:
```python
# Old line (line 361 in instacart_scraper.py):
product_links = soup.find_all('a', class_='e-nn60uq')

# New line:
product_links = soup.find_all('a', class_='product-link-v2')
```

---

### 2. **Location/Address Not Found**

**Issue:** Address suggestions dropdown is empty or doesn't match user input.

**Symptoms:**
- `ElementNotFound` when clicking address suggestion
- Address validation fails
- Results returned from wrong location

**Root Causes:**
- Invalid or incomplete address format
- Address doesn't exist in Instacart's coverage area
- Typos in address string

**Code Location:**
```python
# Lines 279-295 in instacart_scraper.py (search_and_set_location method)
first_suggestion = self.wait.until(
    EC.element_to_be_clickable((By.ID, "address-suggestion-list_0"))
)
first_suggestion.click()
```

**Fixes:**

1. **Validate address format** - Use ZIP code + city, or full street address
   ```python
   # Good addresses:
   "90405"  # ZIP only
   "90405 Santa Monica, CA"
   "2903 Lincoln Blvd, Santa Monica, CA 90405"
   
   # Avoid:
   "Santa Monica"  # Too vague
   "2903 Lincoln"  # Incomplete
   ```

2. **Add address validation** - Before scraping:
   ```python
   def validate_address(address):
       """Check if address has valid format for Instacart"""
       if len(address) < 5:
           raise ValueError("Address too short")
       if not any(char.isdigit() for char in address):
           raise ValueError("Address must contain numbers (ZIP or street number)")
       return True
   ```

3. **Handle empty suggestions** - Add fallback logic:
   ```python
   try:
       first_suggestion = self.wait.until(
           EC.element_to_be_clickable((By.ID, "address-suggestion-list_0")),
           timeout=5
       )
       first_suggestion.click()
   except TimeoutException:
       print(f"No suggestions found for address: {address}")
       # Option: Try without city, just ZIP
       # Option: Raise error and skip this iteration
       # Option: Use default location
       raise ValueError(f"Address not available: {address}")
   ```

---

### 3. **Price Parsing Failures**

**Issue:** Prices contain non-numeric values or unexpected formats.

**Symptoms:**
- Prices stored as "N/A" in database
- Invalid input syntax for numeric column errors
- Multi-part prices not handled (e.g., "Buy 2 for $5")

**Examples:**
```
"$2.79"                    ✅ Standard (handled)
"$11.99"                   ✅ Standard (handled)
"$8.82/lb"                 ⚠️ Price per unit (handled with regex)
"N/A"                      ✅ Explicit N/A (handled)
"No Sale"                  ✅ No sale indicator (handled)
"Buy 2 for $5"             ❌ Multi-pack deals (needs fix)
"Was $9.99 Now $7.99"      ❌ Range prices (needs fix)
"$0.99 - $4.99"            ❌ Price range (needs fix)
"Free with order"          ❌ Non-numeric (needs handling)
```

**Code Location:**
```python
# Lines 72-89 in instacart_scraper.py (parse_price_to_numeric function)
def parse_price_to_numeric(price_str):
    if not price_str or price_str in ("N/A", "No Sale"):
        return None
    
    # Finds first number like 2.79
    m = re.search(r'\d+(?:\.\d+)?', price_str.replace(',', ''))
    if not m:
        return None
    
    try:
        return Decimal(m.group(0))
    except InvalidOperation:
        return None
```

**Fixes for Future:**

1. **Multi-pack deals** - Extract first price:
   ```python
   def parse_price_to_numeric(price_str):
       if not price_str or price_str in ("N/A", "No Sale"):
           return None
       
       # Handle "Buy 2 for $5" → extract $5
       if "for" in price_str.lower():
           price_str = price_str.split("for")[-1]  # Get part after "for"
       
       # Handle "Was $X Now $Y" → use sale price
       if "now" in price_str.lower():
           price_str = price_str.split("now")[-1]  # Get "Now $Y"
       
       # Extract first numeric value
       m = re.search(r'\d+(?:\.\d+)?', price_str.replace(',', ''))
       if not m:
           return None
       
       try:
           return Decimal(m.group(0))
       except InvalidOperation:
           return None
   ```

2. **Price range handling** - Use minimum or average:
   ```python
   # For "$0.99 - $4.99", use $0.99
   if " - " in price_str:
       price_str = price_str.split(" - ")[0]  # Get minimum
   ```

3. **Store raw price** - Add to database:
   ```python
   # Modify flyer_deals table schema:
   # product_price_raw (text) - stores original "$X.XX" string
   # product_price (numeric) - stores parsed numeric value
   ```

4. **Log unparseable prices** - For debugging:
   ```python
   def parse_price_to_numeric(price_str):
       # ... existing code ...
       if m is None:
           print(f"WARNING: Could not parse price: {price_str}")
           # Log to file for analysis
       return None
   ```

---

### 4. **Missing Product Sizes**

**Issue:** Product size element not found, returns "N/A" for all products.

**Symptoms:**
- All products have `product_size: "N/A"`
- Size field is important for analysis but missing

**Root Causes:**
- CSS class `e-cauxk8` changed
- Size displayed in different element (product name or separate section)

**Code Location:**
```python
# Line 437-438 in instacart_scraper.py
size_elem = card.find('div', class_='e-cauxk8')
product['product_size'] = size_elem.get_text(strip=True) if size_elem else 'N/A'
```

**Fixes:**

1. **Add fallback selectors:**
   ```python
   size_elem = card.find('div', class_='e-cauxk8')
   if not size_elem:
       # Try alternative 1: span with size class
       size_elem = card.find('span', class_='product-size')
   if not size_elem:
       # Try alternative 2: look in product description
       desc_elem = card.find('div', class_='product-description')
       if desc_elem:
           text = desc_elem.get_text()
           # Extract size pattern like "24 oz", "12 ct", etc.
           import re
           size_match = re.search(r'(\d+\s*(?:oz|ct|lb|g|ml|count))', text, re.I)
           if size_match:
               size_elem = size_match.group(1)
   ```

2. **Extract from product name** - As last resort:
   ```python
   product_name = name_elem.get_text(strip=True) if name_elem else 'N/A'
   
   # Try to extract size from name
   # e.g., "Organic Whole Milk 64oz" → extract "64oz"
   size_match = re.search(r'(\d+\s*(?:oz|ct|lb|g|ml|pack|count))', product_name, re.I)
   product['product_size'] = size_match.group(1) if size_match else 'N/A'
   ```

---

### 5. **Image Links Not Extracted**

**Issue:** Product images not scraped or stored.

**Symptoms:**
- `image_link: "N/A"` for all products
- Database image_link column is empty

**Root Causes:**
- Image element uses different `data-testid` value
- Image loading is lazy, not present in initial HTML
- Srcset format changed

**Code Location:**
```python
# Lines 440-465 in instacart_scraper.py
image_elem = card.find('img', {'data-testid': 'item-card-image'})
if image_elem:
    srcset = image_elem.get('srcset', '')
    # ... parsing logic ...
```

**Fixes:**

1. **Add multiple image selectors:**
   ```python
   image_elem = card.find('img', {'data-testid': 'item-card-image'})
   if not image_elem:
       # Try alternative: any img tag in card
       image_elem = card.find('img')
   if not image_elem:
       # Try alternative: look for picture element
       picture_elem = card.find('picture')
       if picture_elem:
           image_elem = picture_elem.find('img')
   ```

2. **Handle srcset variations:**
   ```python
   srcset = image_elem.get('srcset', '')
   src = image_elem.get('src', '')
   
   # Try srcset first
   if srcset and '788x788' in srcset:
       # Parse 788x788 URL (highest quality)
       product['image_link'] = extract_highest_quality_from_srcset(srcset)
   elif srcset:
       # Use first URL in srcset
       product['image_link'] = srcset.split(' ')[0]
   elif src:
       # Fallback to src attribute
       product['image_link'] = src
   else:
       # Last resort: construct from product ID if available
       product['image_link'] = 'N/A'
   ```

3. **Make image URLs absolute:**
   ```python
   from urllib.parse import urljoin
   
   if product['image_link'] and not product['image_link'].startswith('http'):
       product['image_link'] = urljoin('https://www.instacart.com', product['image_link'])
   ```

---

## 🟡 Moderate Edge Cases

### 6. **Retailer Name Extraction Failures**

**Issue:** Retailer names come back as "N/A" or incorrect values.

**Symptoms:**
- All products show `retailer_name: "N/A"`
- Retailer names are malformed or incomplete

**Root Causes:**
- URL parameter `retailerSlug=` format changed
- URL structure variation not handled

**Code Location:**
```python
# Lines 369-378 in instacart_scraper.py
href = card.get('href', '')
if 'retailerSlug=' in href:
    retailer = href.split('retailerSlug=')[1].split('&')[0]
else:
    # ... fallback logic ...
```

**Fixes:**

1. **Add URL parameter parsing:**
   ```python
   from urllib.parse import urlparse, parse_qs
   
   href = card.get('href', '')
   if href.startswith('http'):
       parsed_url = urlparse(href)
       params = parse_qs(parsed_url.query)
       retailer = params.get('retailerSlug', ['N/A'])[0]
   else:
       # Relative URL, use existing fallback
       retailer = href.split('-')[-1] if '-' in href else 'N/A'
   ```

2. **Normalize retailer names:**
   ```python
   retailer_names = {
       'ralphs': 'Ralphs',
       'vons': 'Vons',
       'pavilions': 'Pavilions',
       'albertsons': 'Albertsons',
       'sprouts': 'Sprouts Farmers Market'
   }
   
   retailer = retailer_names.get(retailer.lower(), retailer)
   ```

---

### 7. **Scroll Not Loading All Products**

**Issue:** Not all products on the page are loaded when reaching bottom.

**Symptoms:**
- Fewer products found than expected
- Results inconsistent between runs
- Some products on page not in scrape results

**Root Causes:**
- Scroll too fast (content not loaded)
- Scroll height detection misses dynamic content
- Instacart AJAX loading adds products after scroll

**Current Implementation:**
```python
# Lines 320-343 in instacart_scraper.py
def scroll_to_bottom(self):
    last_height = self.driver.execute_script("return document.body.scrollHeight")
    
    while True:
        self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2)  # Wait for content
        new_height = self.driver.execute_script("return document.body.scrollHeight")
        
        if new_height == last_height:
            break
        
        last_height = new_height
```

**Fixes:**

1. **Add maximum scroll iterations** - Prevent infinite loops:
   ```python
   def scroll_to_bottom(self, max_iterations=50):
       last_height = self.driver.execute_script("return document.body.scrollHeight")
       iterations = 0
       
       while iterations < max_iterations:
           self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
           time.sleep(2)
           new_height = self.driver.execute_script("return document.body.scrollHeight")
           
           if new_height == last_height:
               break
           
           last_height = new_height
           iterations += 1
       
       print(f"Scrolling completed after {iterations} iterations")
   ```

2. **Use Intersection Observer API** - More reliable for lazy-loaded content:
   ```python
   # Wait for all images to be visible
   script = """
   return Promise.all(
       Array.from(document.querySelectorAll('img')).map(img =>
           new Promise(resolve => {
               if (img.complete) resolve();
               else img.addEventListener('load', resolve);
           })
       )
   );
   """
   self.wait.until(lambda driver: driver.execute_script(script))
   ```

3. **Configure scroll timing per network:**
   ```python
   # Fast networks: 1 second
   # Slow networks: 3-5 seconds
   scroll_delay = self.detect_network_speed()
   time.sleep(scroll_delay)
   ```

---

### 8. **Database Insert Failures**

**Issue:** Products scrape successfully but fail to insert into database.

**Symptoms:**
- `psycopg2` connection errors
- "invalid input syntax for type numeric" errors
- Connection timeout

**Root Causes:**
- Invalid `DATABASE_URL` format
- SSL certificate issues
- NULL values in non-nullable columns
- Price still contains non-numeric characters

**Code Location:**
```python
# Lines 42-70 in instacart_scraper.py (insert_items_to_db)
```

**Fixes:**

1. **Validate DATABASE_URL format:**
   ```python
   def validate_db_url(url):
       """Ensure DATABASE_URL has correct format"""
       if not url or not url.startswith('postgresql://'):
           raise ValueError("DATABASE_URL must start with postgresql://")
       if 'sslmode' not in url:
           raise ValueError("DATABASE_URL must include sslmode=require for Supabase")
       return True
   ```

2. **Add connection retry logic:**
   ```python
   import time
   from psycopg2 import OperationalError
   
   def insert_items_to_db(records, max_retries=3):
       for attempt in range(max_retries):
           try:
               conn = get_db_connection()
               # ... insert logic ...
               break
           except OperationalError as e:
               if attempt < max_retries - 1:
                   print(f"Connection failed, retry {attempt + 1}...")
                   time.sleep(2 ** attempt)  # Exponential backoff
               else:
                   raise
   ```

3. **Filter NULL prices before insert:**
   ```python
   # Only insert products with valid prices
   valid_records = [r for r in records if r[3] is not None]
   
   if len(valid_records) < len(records):
       print(f"Warning: {len(records) - len(valid_records)} products have no price, skipping")
   
   if valid_records:
       insert_items_to_db(valid_records)
   ```

---

## 🟢 Minor Edge Cases

### 9. **Special Characters in Product Names**

**Issue:** Product names with quotes, apostrophes, or Unicode cause issues.

**Examples:**
- "O'Reilly's Organic Milk"
- "Müller Yogurt"
- 'Product with "quotes"'

**Fix:**
```python
product_name = name_elem.get_text(strip=True)

# Escape special characters
product_name = product_name.replace("'", "''")  # For SQL
product_name = product_name.encode('utf-8', errors='replace').decode('utf-8')
```

---

### 10. **Browser Already Open Error**

**Issue:** `ChromeDriver` port already in use, can't start new browser.

**Symptoms:**
- `Address already in use` error
- Port 9515 (default) already occupied
- Multiple browser windows stuck

**Fix:**
```bash
# Windows: Kill existing Chrome processes
taskkill /F /IM chromedriver.exe

# macOS/Linux:
pkill -f chromedriver
```

---

### 11. **Large CSV Batch Processing Timeout**

**Issue:** Processing 100+ products causes FastAPI timeout.

**Symptoms:**
- 504 Gateway Timeout
- Request hangs indefinitely

**Fix - Add async processing:**
```python
from fastapi import BackgroundTasks

@scrape_router.post("/scrape")
async def scrape_product_post(file: UploadFile, background_tasks: BackgroundTasks):
    data = parse_file(file)
    
    # Return immediately, process in background
    background_tasks.add_task(process_batch, data)
    
    return {"message": "Processing started", "total_items": len(data)}

async def process_batch(data):
    for i in range(1, len(data)):
        product = data[i][0]
        address = data[i][1]
        run_instacart_scraper(product, address, use_proxy=False, save_to_db=True)
```

---

## 📊 Monitoring & Alerts

### Recommended Monitoring

1. **Success Rate** - Track % of products successfully scraped
   ```python
   success_count = sum(1 for p in products if p['product_name'] != 'N/A')
   success_rate = (success_count / len(products)) * 100
   print(f"Success rate: {success_rate}%")
   ```

2. **Price Extraction Rate** - Ensure prices are populated
   ```python
   price_count = sum(1 for p in products if p['sale_price'] != 'N/A')
   price_rate = (price_count / len(products)) * 100
   ```

3. **Database Insert Errors** - Log failures
   ```python
   failed_inserts = []
   try:
       insert_items_to_db(records)
   except Exception as e:
       failed_inserts.append((records, str(e)))
   ```

---

## 🔧 Future Improvements

1. **GraphQL parsing** - If Instacart moves to GraphQL APIs
2. **Headless mode** - Run browser without window (faster, less resource-intensive)
3. **Distributed scraping** - Scale to multiple machines
4. **Machine learning** - Detect selector changes automatically
5. **Caching** - Store results, avoid re-scraping same product/address
6. **Rate limiting** - Implement exponential backoff for Instacart
7. **Analytics dashboard** - Visualize scrape metrics

---

## 📞 Reporting New Edge Cases

When you encounter an edge case not listed here:

1. **Save the raw HTML** - Already done automatically
2. **Document the issue** - Add to this file with:
   - Symptoms observed
   - Root cause analysis
   - Proposed fix
   - Code location
3. **Create a test case** - Add to test suite
4. **Commit and push** - Share fix with team

---

**Last Updated:** 2025-01-14  
**Maintainer:** Alston Cobb  
**Contact:** support@joinprox.com

