"""
Utility functions for Trader Joe's scraper
Includes proxy management, data analysis, and monitoring tools
"""

import os
import json
import time
import random
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import logging
from collections import Counter

logger = logging.getLogger(__name__)


class ProxyManager:
    """Manages proxy rotation and health checking"""
    
    def __init__(self):
        self.proxy_stats = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'last_rotation': datetime.now()
        }
    
    def get_proxy_config(self, session_id: Optional[str] = None) -> Dict:
        """
        Get proxy configuration with optional session ID for sticky sessions
        
        Args:
            session_id: Optional session ID for sticky proxy sessions
            
        Returns:
            Dictionary with proxy configuration
        """
        username = os.getenv('USERNAME')
        password = os.getenv('PASSWORD')
        
        if not username or not password:
            logger.warning("Proxy credentials not found")
            return {}
        
        # Add session ID for sticky sessions if provided
        if session_id:
            username = f"{username}-session-{session_id}"
        
        proxy_config = {
            'proxy': f"http://{username}:{password}@pr.oxylabs.io:7777",
            'username': username,
            'password': password,
            'endpoint': 'pr.oxylabs.io:7777'
        }
        
        return proxy_config
    
    def record_request(self, success: bool):
        """Record proxy request statistics"""
        self.proxy_stats['total_requests'] += 1
        if success:
            self.proxy_stats['successful_requests'] += 1
        else:
            self.proxy_stats['failed_requests'] += 1
    
    def get_success_rate(self) -> float:
        """Get proxy success rate"""
        if self.proxy_stats['total_requests'] == 0:
            return 0.0
        return self.proxy_stats['successful_requests'] / self.proxy_stats['total_requests']
    
    def should_rotate(self) -> bool:
        """Determine if proxy should be rotated based on failure rate"""
        if self.proxy_stats['total_requests'] < 10:
            return False
        
        success_rate = self.get_success_rate()
        return success_rate < 0.7  # Rotate if success rate drops below 70%


class DataAnalyzer:
    """Analyze scraped data for insights"""
    
    @staticmethod
    def analyze_prices(products: List[Dict]) -> Dict:
        """
        Analyze price distribution and statistics
        
        Args:
            products: List of product dictionaries
            
        Returns:
            Dictionary with price analysis
        """
        df = pd.DataFrame(products)
        
        # Clean price data
        def clean_price(price_str):
            if price_str == 'N/A' or not price_str:
                return None
            try:
                return float(price_str.replace('$', '').replace(',', ''))
            except:
                return None
        
        df['price_numeric'] = df['current_price'].apply(clean_price)
        df_clean = df.dropna(subset=['price_numeric'])
        
        if df_clean.empty:
            return {'error': 'No valid price data'}
        
        analysis = {
            'count': len(df_clean),
            'mean_price': df_clean['price_numeric'].mean(),
            'median_price': df_clean['price_numeric'].median(),
            'min_price': df_clean['price_numeric'].min(),
            'max_price': df_clean['price_numeric'].max(),
            'std_dev': df_clean['price_numeric'].std(),
            'price_range': df_clean['price_numeric'].max() - df_clean['price_numeric'].min()
        }
        
        # Find most common price points
        price_counts = Counter(df_clean['price_numeric'].round(2))
        analysis['most_common_prices'] = price_counts.most_common(5)
        
        return analysis
    
    @staticmethod
    def compare_locations(data_by_location: Dict[str, List[Dict]]) -> pd.DataFrame:
        """
        Compare prices across different locations
        
        Args:
            data_by_location: Dictionary mapping location to product list
            
        Returns:
            DataFrame with location comparison
        """
        comparison_data = []
        
        for location, products in data_by_location.items():
            df = pd.DataFrame(products)
            for _, product in df.iterrows():
                comparison_data.append({
                    'location': location,
                    'product_name': product['product_name'],
                    'price': product['current_price'],
                    'size': product.get('product_size', 'N/A')
                })
        
        comparison_df = pd.DataFrame(comparison_data)
        
        # Pivot to show prices by location
        pivot_table = comparison_df.pivot_table(
            index='product_name',
            columns='location',
            values='price',
            aggfunc='first'
        )
        
        return pivot_table
    
    @staticmethod
    def find_price_changes(historical_data: List[Dict]) -> List[Dict]:
        """
        Identify price changes over time
        
        Args:
            historical_data: List of product data with timestamps
            
        Returns:
            List of price changes detected
        """
        df = pd.DataFrame(historical_data)
        df['scraped_at'] = pd.to_datetime(df['scraped_at'])
        df = df.sort_values(['product_name', 'scraped_at'])
        
        price_changes = []
        
        for product in df['product_name'].unique():
            product_df = df[df['product_name'] == product].copy()
            
            if len(product_df) < 2:
                continue
            
            # Compare consecutive prices
            for i in range(1, len(product_df)):
                prev_price = product_df.iloc[i-1]['current_price']
                curr_price = product_df.iloc[i]['current_price']
                
                if prev_price != curr_price:
                    change = {
                        'product_name': product,
                        'old_price': prev_price,
                        'new_price': curr_price,
                        'change_date': product_df.iloc[i]['scraped_at'],
                        'previous_date': product_df.iloc[i-1]['scraped_at']
                    }
                    
                    # Calculate percentage change
                    try:
                        old_val = float(prev_price.replace('$', ''))
                        new_val = float(curr_price.replace('$', ''))
                        change['percent_change'] = ((new_val - old_val) / old_val) * 100
                    except:
                        change['percent_change'] = None
                    
                    price_changes.append(change)
        
        return price_changes


class RateLimiter:
    """Rate limiting for respectful scraping"""
    
    def __init__(self, requests_per_minute: int = 10):
        self.requests_per_minute = requests_per_minute
        self.request_times = []
    
    def wait_if_needed(self):
        """Wait if rate limit would be exceeded"""
        now = datetime.now()
        
        # Remove requests older than 1 minute
        self.request_times = [
            t for t in self.request_times 
            if (now - t).seconds < 60
        ]
        
        # Check if we're at the limit
        if len(self.request_times) >= self.requests_per_minute:
            # Calculate wait time
            oldest_request = min(self.request_times)
            wait_time = 60 - (now - oldest_request).seconds
            
            if wait_time > 0:
                logger.info(f"Rate limit reached. Waiting {wait_time} seconds...")
                time.sleep(wait_time)
        
        # Record this request
        self.request_times.append(now)
    
    def add_jitter(self, min_delay: float = 2, max_delay: float = 5):
        """Add random delay to appear more human-like"""
        delay = random.uniform(min_delay, max_delay)
        time.sleep(delay)


class DataExporter:
    """Export scraped data in various formats"""
    
    @staticmethod
    def to_json(products: List[Dict], filename: str):
        """Export to JSON format"""
        with open(filename, 'w') as f:
            json.dump(products, f, indent=2, default=str)
        logger.info(f"Exported {len(products)} products to {filename}")
    
    @staticmethod
    def to_excel(products: List[Dict], filename: str):
        """Export to Excel with formatting"""
        df = pd.DataFrame(products)
        
        with pd.ExcelWriter(filename, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Products', index=False)
            
            # Auto-adjust column widths
            worksheet = writer.sheets['Products']
            for column in df:
                column_length = max(df[column].astype(str).map(len).max(), len(column))
                col_idx = df.columns.get_loc(column)
                worksheet.column_dimensions[chr(65 + col_idx)].width = column_length + 2
        
        logger.info(f"Exported {len(products)} products to {filename}")
    
    @staticmethod
    def generate_report(products: List[Dict], filename: str):
        """Generate a comprehensive report"""
        analyzer = DataAnalyzer()
        
        with open(filename, 'w') as f:
            f.write("TRADER JOE'S PRODUCT SCRAPING REPORT\n")
            f.write("=" * 50 + "\n\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Total Products: {len(products)}\n\n")
            
            # Price analysis
            price_analysis = analyzer.analyze_prices(products)
            f.write("PRICE ANALYSIS\n")
            f.write("-" * 30 + "\n")
            for key, value in price_analysis.items():
                if key != 'most_common_prices':
                    f.write(f"{key}: {value:.2f}\n" if isinstance(value, float) else f"{key}: {value}\n")
            
            f.write("\nMost Common Prices:\n")
            if 'most_common_prices' in price_analysis:
                for price, count in price_analysis['most_common_prices']:
                    f.write(f"  ${price:.2f}: {count} products\n")
            
            # Product categories
            f.write("\n\nPRODUCT SUMMARY\n")
            f.write("-" * 30 + "\n")
            
            df = pd.DataFrame(products)
            for column in ['product_name', 'product_size']:
                if column in df.columns:
                    top_values = df[column].value_counts().head(10)
                    f.write(f"\nTop {column}:\n")
                    for value, count in top_values.items():
                        f.write(f"  {value}: {count}\n")
        
        logger.info(f"Generated report: {filename}")


class CacheManager:
    """Manage caching of scraped data"""
    
    def __init__(self, cache_dir: str = "cache"):
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)
    
    def get_cache_key(self, zip_code: str, search_query: str) -> str:
        """Generate cache key for a search"""
        return f"{zip_code}_{search_query.replace(' ', '_')}"
    
    def is_cached(self, zip_code: str, search_query: str, max_age_hours: int = 24) -> bool:
        """Check if valid cached data exists"""
        cache_key = self.get_cache_key(zip_code, search_query)
        cache_file = os.path.join(self.cache_dir, f"{cache_key}.json")
        
        if not os.path.exists(cache_file):
            return False
        
        # Check age
        file_age = datetime.now() - datetime.fromtimestamp(os.path.getmtime(cache_file))
        return file_age.total_seconds() < (max_age_hours * 3600)
    
    def load_cache(self, zip_code: str, search_query: str) -> Optional[List[Dict]]:
        """Load cached data"""
        cache_key = self.get_cache_key(zip_code, search_query)
        cache_file = os.path.join(self.cache_dir, f"{cache_key}.json")
        
        try:
            with open(cache_file, 'r') as f:
                return json.load(f)
        except:
            return None
    
    def save_cache(self, zip_code: str, search_query: str, products: List[Dict]):
        """Save data to cache"""
        cache_key = self.get_cache_key(zip_code, search_query)
        cache_file = os.path.join(self.cache_dir, f"{cache_key}.json")
        
        with open(cache_file, 'w') as f:
            json.dump(products, f, indent=2, default=str)
    
    def clear_cache(self, older_than_hours: Optional[int] = None):
        """Clear cache files"""
        for filename in os.listdir(self.cache_dir):
            file_path = os.path.join(self.cache_dir, filename)
            
            if older_than_hours:
                file_age = datetime.now() - datetime.fromtimestamp(os.path.getmtime(file_path))
                if file_age.total_seconds() < (older_than_hours * 3600):
                    continue
            
            os.remove(file_path)
            logger.info(f"Removed cache file: {filename}")


# Example usage
if __name__ == "__main__":
    print("Trader Joe's Scraper Utilities")
    print("=" * 50)
    
    # Test proxy manager
    proxy_mgr = ProxyManager()
    config = proxy_mgr.get_proxy_config(session_id="test123")
    print(f"\nProxy config: {config.get('endpoint', 'Not configured')}")
    
    # Test rate limiter
    limiter = RateLimiter(requests_per_minute=5)
    print("\nTesting rate limiter (5 requests/minute)...")
    for i in range(3):
        limiter.wait_if_needed()
        print(f"  Request {i+1} sent")
    
    # Test cache manager
    cache = CacheManager()
    print(f"\nCache directory: {cache.cache_dir}")
    
    print("\n✅ Utilities loaded successfully!")
