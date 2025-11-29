# Trader Joe's Web Scraper

A robust web scraper for Trader Joe's website built with Selenium and Oxylabs residential proxies. Based on the architecture of our Instacart scraper but specifically designed for traderjoes.com.

## Features

- **Automated Navigation**: Handles location setting, search, and product browsing
- **Proxy Support**: Integrated Oxylabs residential proxy rotation
- **Data Extraction**: Scrapes product names, prices, sizes, and images
- **Multiple Storage Options**: CSV files and optional Supabase database
- **Batch Processing**: Handle multiple searches and locations
- **Price Monitoring**: Track price changes over time
- **Error Handling**: Robust error handling and retry logic

## Architecture

This scraper follows the same robust architecture as our Instacart scraper:

- Selenium WebDriver for browser automation
- Oxylabs residential proxies for IP rotation
- Modular design with separate database integration
- Comprehensive logging and error handling

## Installation

1. **Clone/Download the files**:

   ```bash
   # Create a project directory
   mkdir traderjoes_scraper
   cd traderjoes_scraper
   ```

2. **Create virtual environment**:

   ```bash
   python -m venv venv

   # Activate it:
   # Windows:
   venv\Scripts\activate
   # Mac/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies**:

   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**:

   ```bash
   # Copy the template
   cp .env.template .env

   # Edit .env file and add your credentials:
   # - USERNAME=your_username
   # - PASSWORD=your_password
   # - (Optional) Supabase credentials
   ```

## Quick Start

### Basic Usage

```python
from traderjoes_scraper import TraderJoesScraper

# Initialize scraper
scraper = TraderJoesScraper(use_proxy=True, headless=False)

try:
    # Scrape products
    products = scraper.scrape(
        zip_code="60047",      # Lake Zurich, IL
        search_query="milk"    # Product to search
    )

    # Save to CSV
    scraper.save_to_csv(products, "tj_products.csv")

    # Display results
    for product in products:
        print(f"{product['product_name']}: {product['current_price']}")

finally:
    scraper.close()
```

### Run Examples

```bash
# Run the interactive examples menu
python usage_examples.py

# Or run the main scraper directly
python traderjoes_scraper.py
```

## Scraping Flow

The scraper follows this exact flow based on your instructions:

1. **Navigate to Homepage**: Opens traderjoes.com/home
2. **Set Location**:
   - Clicks location button
   - Enters ZIP code
   - Selects first store result
3. **Search Products**:
   - Opens search interface
   - Enters product query
   - Clicks "All Products" if available
4. **Extract Data**:
   - Product name
   - Current price
   - Product size
   - Image URL
   - Retailer name (always "Trader Joe's")

## File Structure

```
traderjoes_scraper/
│
├── traderjoes_scraper.py      # Main scraper class
├── database_integration.py    # Supabase database support
├── usage_examples.py          # Example usage scripts
├── requirements.txt           # Python dependencies
├── .env.template             # Environment variables template
├── .env                      # Your actual credentials (don't commit!)
├── README.md                 # This file
└── logs/
    └── traderjoes_scraper.log   # Scraping logs
```

## Examples

### 1. Multiple Product Search

```python
scraper = TraderJoesScraper(use_proxy=True)
products_to_search = ["milk", "eggs", "bread", "cheese"]

for product in products_to_search:
    results = scraper.scrape("60047", product)
    scraper.save_to_csv(results, f"tj_{product}.csv")
    time.sleep(5)  # Respectful delay
```

### 2. Multi-Location Price Comparison

```python
locations = ["60047", "10013", "90210"]  # IL, NY, CA
product = "organic milk"

for zip_code in locations:
    scraper = TraderJoesScraper(use_proxy=True)
    products = scraper.scrape(zip_code, product)
    # Compare prices across locations
```

### 3. Database Integration

```python
from database_integration import TraderJoesScraperWithDB

scraper = TraderJoesScraperWithDB(use_database=True)
results = scraper.scrape_and_save(
    zip_code="60047",
    search_queries=["milk", "eggs", "bread"]
)
```

## Database Setup (Optional)

If using Supabase for data storage:

1. Create a Supabase account and project
2. Run this SQL in Supabase SQL editor:

```sql
CREATE TABLE traderjoes_products (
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
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_product_name ON traderjoes_products(product_name);
CREATE INDEX idx_zip_code ON traderjoes_products(zip_code);
```

3. Add credentials to `.env`:

```
SUPABASE_URL=your_project_url
SUPABASE_KEY=your_anon_key
```

## Configuration Options

### Scraper Parameters

- `use_proxy`: Enable/disable Oxylabs proxy (default: True)
- `headless`: Run browser in headless mode (default: False)

### Environment Variables

- `USERNAME`: Your Oxylabs username
- `PASSWORD`: Your Oxylabs password
- `SUPABASE_URL`: (Optional) Supabase project URL
- `SUPABASE_KEY`: (Optional) Supabase anon key
- `DEFAULT_ZIP_CODE`: Default ZIP code for searches

## Troubleshooting

### Common Issues

1. **Proxy Connection Failed**:

   - Verify Oxylabs credentials in `.env`
   - Check proxy endpoint (default: pr.oxylabs.io:7777)
   - Try running without proxy: `use_proxy=False`

2. **Elements Not Found**:

   - Website structure may have changed
   - Check browser is not in headless mode for debugging
   - Review logs in `traderjoes_scraper.log`

3. **Slow Performance**:
   - Trader Joe's site can be slow to load
   - Increase wait times in the code
   - Ensure stable internet connection

### Debug Mode

Enable detailed logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Best Practices

1. **Respectful Scraping**:

   - Add delays between searches (5-10 seconds)
   - Don't overwhelm the server with requests
   - Rotate proxies to distribute load

2. **Error Handling**:

   - Always use try-finally to close browser
   - Log errors for debugging
   - Implement retry logic for failed requests

3. **Data Management**:
   - Regular backups of scraped data
   - Clean old records periodically
   - Validate data before storage

## Legal Notice

This scraper is for educational and personal use. Always:

- Review Trader Joe's Terms of Service
- Respect robots.txt guidelines
- Use responsibly and ethically
- Consider reaching out for official API access

## Comparison with Instacart Scraper

| Feature         | Instacart Scraper          | Trader Joe's Scraper  |
| --------------- | -------------------------- | --------------------- |
| Platform        | instacart.com              | traderjoes.com        |
| Store Selection | Multiple retailers         | Trader Joe's only     |
| Location Method | ZIP code + store selection | ZIP code only         |
| Search Flow     | Direct search              | Search → All Products |
| Data Points     | Price, size, store, image  | Price, size, image    |
| Database        | Supabase                   | Supabase              |
| Proxy Support   | Oxylabs                    | Oxylabs               |

## Support

For issues or questions:

1. Check the logs in `traderjoes_scraper.log`
2. Review the examples in `usage_examples.py`
3. Ensure all dependencies are installed
4. Verify website structure hasn't changed

## Next Steps

1. **Test the scraper** with a simple search
2. **Set up database** if you want historical data
3. **Configure monitoring** for price tracking
4. **Customize** for your specific needs

---

Built with the same robust architecture as our Instacart scraper, adapted specifically for Trader Joe's website structure.
