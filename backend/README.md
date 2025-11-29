# 🥚 Instacart Scraper – Prox Data Pipeline

This Python scraper automates product data extraction from **Instacart**, including prices, retailer names, and product sizes.  
It uses **Selenium** for browser automation, **BeautifulSoup** for HTML parsing, and **psycopg2** to insert structured results into a **Supabase (PostgreSQL)** database.

---

## 🚀 Features

✅ Automates Instacart search flow and sets store location  
✅ Scrapes product data across multiple retailers  
✅ Parses name, price, size, and retailer metadata  
✅ Cleans and converts prices to numeric format  
✅ Bulk-inserts results directly into Supabase database  
✅ Optional Oxylabs proxy integration for residential IP routing  
✅ Batched CSV ingestion for bulk scraping operations  
✅ FastAPI integration for API-based scraping

---

## 🧱 Tech Stack

| Component                   | Purpose                                |
| --------------------------- | -------------------------------------- |
| **Python 3.11+**            | Runtime environment                    |
| **Selenium + ChromeDriver** | Automates browser interaction          |
| **BeautifulSoup4**          | HTML parsing                           |
| **psycopg2-binary**         | PostgreSQL/Supabase integration        |
| **dotenv**                  | Environment variable management        |
| **webdriver-manager**       | Auto-installs and manages ChromeDriver |
| **FastAPI**                 | REST API framework                     |
| **Pandas**                  | CSV/data processing                    |

---

## 📦 Installation & Setup

### 1️⃣ Clone the Repository

```bash
git clone https://github.com/<yourusername>/instacart-scraper.git
cd instacart-scraper
```

### 2️⃣ Create & Activate a Virtual Environment

```bash
python -m venv venv
.\venv\Scripts\activate   # Windows
# or
source venv/bin/activate  # macOS/Linux
```

### 3️⃣ Install Dependencies

```bash
pip install -r requirements.txt
```

If you don't have a `requirements.txt` yet, create one with:

```bash
pip install selenium beautifulsoup4 psycopg2-binary python-dotenv webdriver-manager pandas fastapi uvicorn
pip freeze > requirements.txt
```

### 4️⃣ Environment Variables

Create a `.env` file in the root directory:

```env
# Database Connection (Supabase)
DATABASE_URL=postgresql://<user>:<password>@<host>:5432/<database>?sslmode=require

# Oxylabs Credentials (Optional - only needed if use_proxy=True)
USERNAME=your_USERNAME
PASSWORD=your_PASSWORD
```

**💡 Notes:**

- `DATABASE_URL` should point to your Supabase Postgres instance
- The connection string must include `?sslmode=require` for Supabase
- Oxylabs credentials are optional; if left blank, scraping runs without a proxy
- Keep `.env` in your `.gitignore` file

---

## ⚙️ Running Locally

### Option 1: Without Proxy (Direct Instacart)

```python
from instacart_scraper import run_instacart_scraper

products = run_instacart_scraper(
    product_query="eggs",
    address="2903 Lincoln Blvd, Santa Monica, CA 90405",
    use_proxy=False,  # Direct connection - no Oxylabs
    save_to_db=False,
    save_csv=True
)
```

**Pros:**

- Faster (no proxy overhead)
- No Oxylabs credits needed
- Simple setup

**Cons:**

- May encounter Instacart rate limiting
- Geographic restrictions might apply

### Option 2: With Oxylabs Proxy

```python
from instacart_scraper import run_instacart_scraper

products = run_instacart_scraper(
    product_query="eggs",
    address="2903 Lincoln Blvd, Santa Monica, CA 90405",
    use_proxy=True,  # Routes through Oxylabs residential proxy
    save_to_db=False,
    save_csv=True
)
```

**Requirements:**

- Active Oxylabs account with residential proxy credits
- `USERNAME` and `PASSWORD` set in `.env`

**Pros:**

- Bypasses rate limiting
- Residential IP reduces detection risk
- Can scrape across different geographic locations

**Cons:**

- Slower (proxy adds latency)
- Oxylabs subscription required
- Each request consumes proxy credits

### Running from Command Line

```bash
# Simple run without proxy
python instacart_scraper.py

# Or via FastAPI (see next section)
uvicorn main:app --reload
```

---

## 📤 Batched CSV Ingestion

The scraper supports processing multiple products and addresses from a CSV file, automating bulk scraping operations.

### CSV Format

Create an Excel or CSV file with columns: `product`, `address`

**Example:** `products_to_scrape.csv`

```
product,address
eggs,"2903 Lincoln Blvd, Santa Monica, CA 90405"
Greek Yogurt,"12121 W Olympic Blvd, Los Angeles, CA 90064"
ribeye steak,"1637 Virginia Avenue, Charlottesville, VA 22903"
bread,"90210 Sunset Boulevard, Los Angeles, CA 90069"
```

### Processing Batched Uploads via FastAPI

The project includes a FastAPI endpoint for batched CSV processing:

**Upload CSV/Excel file:**

```bash
curl -X POST "http://localhost:8000/scrape" -F "file=@products_to_scrape.csv"
```

**Python equivalent:**

```python
import requests

with open('products_to_scrape.csv', 'rb') as f:
    response = requests.post(
        'http://localhost:8000/scrape',
        files={'file': f}
    )
    print(response.json())
```

### How It Works

The `scrape.py` FastAPI endpoint (`POST /scrape`):

1. **Accepts CSV or Excel** (.csv, .xlsx, .xls)
2. **Parses file** - Extracts product name and address from rows
3. **Iterates through rows** - Processes each product/address combination
4. **Calls scraper** - `run_instacart_scraper()` for each row
5. **Saves to database** - Results automatically inserted (if `save_to_db=True`)
6. **Returns results** - JSON response with all processed data

**Code reference:**

```python
@scrape_router.post("/scrape")
async def scrape_product_post(file: UploadFile = File(...)):
    # Accepts CSV or Excel
    # Iterates: for i in range(1, len(data)):
    #     product = data[i][0]
    #     address = data[i][1]
    #     results = run_instacart_scraper(product, address, use_proxy=False, save_to_db=True)
```

### Running Batch Ingestion

**Step 1: Start FastAPI server**

```bash
uvicorn main:app --reload
```

**Step 2: Upload CSV**

```bash
# Using curl
curl -X POST "http://localhost:8000/scrape" -F "file=@your_file.csv"

# Using Python
import requests
with open('your_file.csv', 'rb') as f:
    requests.post('http://localhost:8000/scrape', files={'file': f})
```

**Expected Output:**

```json
{
  "data": [
    ["product", "address"],
    ["eggs", "2903 Lincoln Blvd, Santa Monica, CA 90405"],
    ["Greek Yogurt", "12121 W Olympic Blvd, Los Angeles, CA 90064"]
  ]
}
```

---

## ⚙️ Configuration Settings: Viewport & Scroll Behavior

The scraper's browser automation includes configurable viewport and scroll settings for optimal content loading.

### Key Configuration Parameters

All settings are in the `InstacartScraper` class (`instacart_scraper.py`):

#### 1. **Browser Viewport**

```python
# In setup_driver() method:
chrome_options.add_argument('--start-maximized')  # Opens browser in fullscreen
```

**Options:**

- `--start-maximized` (default): Full screen
- `--window-size=1920,1080`: Specific resolution
- `--headless`: Run in background (no visible window)

#### 2. **Wait Timeouts**

```python
# In setup_driver() method:
self.wait = WebDriverWait(self.driver, 20)  # 20-second timeout for element waits
```

**Modify for:**

- `10` - Faster networks, simple pages
- `20` - Default, handles most cases
- `30+` - Slow networks or heavily loaded pages

#### 3. **Scroll Behavior**

```python
def scroll_to_bottom(self):
    """Scroll to the bottom of the page to load all lazy-loaded content"""
    # Get initial scroll height
    last_height = self.driver.execute_script("return document.body.scrollHeight")

    while True:
        # Scroll to bottom
        self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")

        # Wait for content to load
        time.sleep(2)  # ← Configurable delay between scrolls

        # Check if more content loaded
        new_height = self.driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break

        last_height = new_height
```

**Adjust scroll timing:**

- `time.sleep(1)` - Fast scrolling (may miss lazy-loaded content)
- `time.sleep(2)` - Default, balanced
- `time.sleep(3-5)` - Slow scrolling (ensures all content loads, slower overall)

#### 4. **Step Delays in search_and_set_location()**

```python
time.sleep(3)   # After opening Instacart
time.sleep(5)   # After entering search query
time.sleep(3)   # Before entering address
time.sleep(3)   # Waiting for suggestions
time.sleep(5)   # After saving address
```

**These control:**

- Page transition delays
- Dynamic content loading
- JavaScript execution time

**Optimization:**

- Network is slow? Increase delays
- Network is fast? Reduce delays (min ~2 seconds)
- Tests failing? Increase delays

#### 5. **Anti-Detection Settings**

```python
# In setup_driver() method:
chrome_options.add_argument('--disable-blink-features=AutomationControlled')
chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
chrome_options.add_experimental_option('useAutomationExtension', False)

# Stealth JavaScript
self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
```

These prevent Instacart from detecting automated browser access.

### Customizing Config

To customize for your environment, modify `instacart_scraper.py`:

```python
# Example: Faster scraping for high-speed connections
class InstacartScraper:
    def __init__(self, use_proxy=True, scroll_delay=1, wait_timeout=10):
        self.scroll_delay = scroll_delay
        self.wait_timeout = wait_timeout
        self.use_proxy = use_proxy

    def setup_driver(self):
        # ... existing code ...
        self.wait = WebDriverWait(self.driver, self.wait_timeout)

    def scroll_to_bottom(self):
        # ... existing code ...
        time.sleep(self.scroll_delay)  # Use configurable delay
```

**Usage:**

```python
# Fast configuration
scraper = InstacartScraper(use_proxy=False, scroll_delay=1, wait_timeout=10)

# Slow configuration (reliable)
scraper = InstacartScraper(use_proxy=True, scroll_delay=3, wait_timeout=30)
```

---

## 🗄️ Database Schema

Expected Supabase table: `flyer_deals`

| Column          | Type               | Description                            |
| --------------- | ------------------ | -------------------------------------- |
| `id`            | serial primary key | Auto-generated                         |
| `retailer`      | text               | Retailer slug (e.g., "ralphs", "vons") |
| `zip_code`      | text               | Full address string or ZIP code        |
| `product_name`  | text               | Cleaned product title                  |
| `product_price` | numeric            | Parsed price (e.g., 2.79)              |
| `product_size`  | text               | Product size (e.g., "12 ct")           |
| `image_link`    | text               | Product image URL                      |

---

## 🧠 How It Works

1. **Launch Selenium ChromeDriver** - Starts Chrome browser (optionally through Oxylabs proxy)
2. **Navigate Instacart UI** - Loads homepage, enters search query, sets delivery location
3. **Scrape Product Data** - Extracts all product cards on the page
4. **Parse HTML** - BeautifulSoup extracts name, price, size, retailer, image
5. **Clean & Format Data** - Removes $ signs, converts prices to Decimal
6. **Insert Into Supabase** - Bulk insert via psycopg2

---

## 🔍 Example Usage

### Single Product Search

```python
from instacart_scraper import run_instacart_scraper

products = run_instacart_scraper(
    product_query="greek yogurt",
    address="90405",
    use_proxy=False,
    save_to_db=True,
    save_csv=True
)

# Display results
for product in products[:5]:
    print(f"{product['product_name']} - {product['sale_price']} @ {product['retailer_name']}")
```

### Via FastAPI

```bash
# Start server
uvicorn main:app --reload --port 8000

# Upload and process CSV (in another terminal)
curl -X POST "http://localhost:8000/scrape" -F "file=@products.csv"
```

---

## 📚 Documentation Files

- **README.md** (this file) - Main documentation
- **docs/EDGE_CASES.md** - Known parsing issues and fixes

---

## 🧰 Debugging Tips

| Problem                                           | Possible Cause                             | Fix                                                                 |
| ------------------------------------------------- | ------------------------------------------ | ------------------------------------------------------------------- |
| `ModuleNotFoundError: No module named 'psycopg2'` | Missing dependency                         | Run `pip install psycopg2-binary`                                   |
| `invalid input syntax for type numeric`           | Price still contains $ or non-numeric text | Confirm `parse_price_to_numeric()` is active                        |
| Browser freezes                                   | Instacart UI updated or driver outdated    | Update Chrome and rerun `pip install webdriver-manager --upgrade`   |
| Proxy errors                                      | Wrong Oxylabs credentials                  | Double-check `.env` values, test credentials in Oxylabs dashboard   |
| No products found                                 | Instacart page structure changed           | Check saved HTML file (`instacart_raw_*.html`) to inspect structure |
| `ElementNotFound`                                 | CSS class names changed                    | See **docs/EDGE_CASES.md** for selector updates                     |

---

## 📂 File Structure

```
instacart-scraper/
│
├── instacart_scraper.py         # Main scraper logic & InstacartScraper class
├── scrape.py                    # FastAPI route for /scrape endpoint
├── main.py                      # FastAPI app initialization
├── .env                         # Environment variables (NOT in git)
├── requirements.txt             # Python dependencies
├── README.md                    # Main documentation (this file)
├── docs/
│   └── EDGE_CASES.md           # Known parsing edge-cases & fixes
├── venv/                        # Virtual environment (ignored by git)
└── instacart_raw_*.html         # Saved raw HTML for debugging (auto-generated)
```

---

## 🧪 Testing

### Unit Test Example

```python
# Test without proxy
scraper = InstacartScraper(use_proxy=False)
products = scraper.scrape("eggs", "90405")
assert len(products) > 0, "Should find at least one product"
assert all('product_name' in p for p in products), "All products should have names"
```

### Integration Test

```bash
# Full pipeline test
pytest tests/test_scraper.py -v
```

---

## 🌐 Proxy Configuration (Optional)

### With Oxylabs

```python
scraper = InstacartScraper(use_proxy=True)
# Requires USERNAME and PASSWORD in .env
```

### Without Proxy (Local)

```python
scraper = InstacartScraper(use_proxy=False)
# Direct connection to Instacart
```

---

## 📋 License & Attribution

© 2025 Prox Technologies, Inc.

This project is proprietary and intended for internal data ingestion pipelines.
Unauthorized distribution or scraping for commercial purposes is prohibited.

**Maintainer:** Alston Cobb  
**Project:** Prox – Grocery Price Intelligence Platform  
**Contact:** support@joinprox.com

---

## 🔄 Git Workflow

Push changes to GitHub:

```bash
git add .
git commit -m "Update documentation and configuration"
git push origin main
```

---

## 📞 Support & Issues

For bugs, feature requests, or questions:

1. Check `docs/EDGE_CASES.md` for known issues
2. Review saved HTML files (`instacart_raw_*.html`) for debugging
3. Check browser console for JavaScript errors
4. Contact maintainer or create an issue in the repository
