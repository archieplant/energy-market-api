"""
N2EX Pricing Data Collector
Fetches UK day-ahead electricity prices from Elexon BMRS API (No Auth Required)
"""

import requests
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import pytz
from config.settings import settings

logger = logging.getLogger(__name__)

class N2EXPricingCollector:
    """Collector for N2EX day-ahead electricity pricing data from Elexon BMRS API"""
    
    def __init__(self):
        self.base_url = settings.N2EX_BASE_URL
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Energy Market API/1.0'
        })
    
    def _make_request(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Make request to Elexon BMRS API"""
        url = f"{self.base_url}{endpoint}"
        
        try:
            logger.debug(f"Requesting N2EX data from {url}")
            response = self.session.get(url, params=params, timeout=settings.REQUEST_TIMEOUT)
            response.raise_for_status()
            
            data = response.json()
            return data
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching N2EX pricing data: {e}")
            raise Exception(f"Failed to fetch N2EX pricing data: {str(e)}")
    
    def get_daily_prices(self, date: Optional[datetime] = None) -> Dict[str, Any]:
        """Get N2EX day-ahead prices for a specific date"""
        if not date:
            date = datetime.now()
        
        from_time = date.strftime("%Y-%m-%dT00:00Z")
        to_time = date.strftime("%Y-%m-%dT23:59Z")
        
        params = {
            'from': from_time,
            'to': to_time,
            'dataProviders': 'N2EXMIDP',
            'format': 'json'
        }
        
        data = self._make_request('/balancing/pricing/market-index', params)
        
        if not data.get('data'):
            logger.warning(f"No N2EX pricing data found for {date.strftime('%Y-%m-%d')}")
            return None
        
        # Process the settlement periods and filter out zero prices
        settlement_data = data['data']
        prices = [item['price'] for item in settlement_data 
                 if item.get('price') is not None and item.get('price') > 0]
        
        if not prices:
            logger.warning(f"No valid (non-zero) prices found for {date.strftime('%Y-%m-%d')}")
            # Return structure but indicate no valid prices
            return {
                'date': date.strftime('%Y-%m-%d'),
                'average_price': 0,
                'max_price': 0,
                'min_price': 0,
                'settlement_periods': len(settlement_data),
                'valid_prices': 0,
                'settlement_data': settlement_data,
                'status': 'no_valid_prices'
            }
        
        return {
            'date': date.strftime('%Y-%m-%d'),
            'average_price': round(sum(prices) / len(prices), 2),
            'max_price': max(prices),
            'min_price': min(prices),
            'settlement_periods': len(settlement_data),
            'valid_prices': len(prices),
            'settlement_data': settlement_data,
            'status': 'success'
        }
    
    def get_data(self) -> Dict[str, Any]:
        """Main method to get comprehensive N2EX pricing data"""
        try:
            logger.info("Fetching N2EX pricing data")
            
            # Try today first
            today = datetime.now()
            today_data = self.get_daily_prices(today)
            
            # Try yesterday as backup
            yesterday = today - timedelta(days=1)
            yesterday_data = self.get_daily_prices(yesterday)
            
            return {
                'timestamp': datetime.now(pytz.UTC).isoformat(),
                'source': 'Elexon BMRS Insights (N2EX)',
                'today': today_data,
                'yesterday': yesterday_data,
                'data_quality': 'live_api',
                'note': 'Zero prices may indicate no trading or data not yet available'
            }
            
        except Exception as e:
            logger.error(f"Error in N2EX data collection: {e}")
            raise Exception(f"Failed to collect N2EX pricing data: {str(e)}")

# Maintain backward compatibility with existing function-based API
def get_n2ex_pricing():
    """Fetch electricity pricing data from Elexon BMRS API - backward compatible wrapper"""
    try:
        collector = N2EXPricingCollector()
        data = collector.get_data()
        
        logger.info("Successfully fetched N2EX pricing data")
        return data
        
    except Exception as e:
        logger.error(f"Error fetching N2EX pricing data: {e}")
        raise

def main():
    """Test the N2EX pricing collector"""
    import logging
    
    logging.basicConfig(level=logging.INFO)
    
    try:
        collector = N2EXPricingCollector()
        data = collector.get_data()
        
        print("N2EX Pricing Data:")
        print(f"Today: {data['today']}")
        print(f"Yesterday: {data['yesterday']}")
        
    except Exception as e:
        print(f"N2EX pricing test failed: {e}")

if __name__ == "__main__":
    main()