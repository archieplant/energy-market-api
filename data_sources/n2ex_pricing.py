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
        """Get day-ahead electricity prices with APXMIDP as primary source"""
        if not date:
            date = datetime.now()
        
        from_time = date.strftime("%Y-%m-%dT00:00Z")
        to_time = date.strftime("%Y-%m-%dT23:59Z")
        
        params = {
            'from': from_time,
            'to': to_time,
            'format': 'json'
        }
        
        # Use MID dataset which has reliable APXMIDP data
        data = self._make_request('/datasets/MID', params)
        
        if not data.get('data'):
            logger.warning(f"No electricity pricing data found for {date.strftime('%Y-%m-%d')}")
            return None
        
        # Try APXMIDP first (most reliable), then fallback to N2EXMIDP
        data_providers = ['APXMIDP', 'N2EXMIDP']
        
        for provider in data_providers:
            # Filter data for specific provider
            provider_data = [item for item in data['data'] 
                            if item.get('dataProvider') == provider]
            
            if provider_data:
                # Include negative prices (common in renewables-heavy periods)
                prices = [item['price'] for item in provider_data 
                         if item.get('price') is not None]
                
                if prices:
                    logger.info(f"Using {provider} data with {len(prices)} price points")
                    return {
                        'date': date.strftime('%Y-%m-%d'),
                        'average_price': round(sum(prices) / len(prices), 2),
                        'max_price': max(prices),
                        'min_price': min(prices),
                        'settlement_periods': len(provider_data),
                        'valid_prices': len(prices),
                        'data_provider': provider,
                        'settlement_data': provider_data[:10],  # Limit response size
                        'status': 'success'
                    }
        
        # No valid data from any provider
        logger.warning(f"No valid pricing data found for {date.strftime('%Y-%m-%d')}")
        return {
            'date': date.strftime('%Y-%m-%d'),
            'average_price': 0,
            'max_price': 0,
            'min_price': 0,
            'settlement_periods': 0,
            'valid_prices': 0,
            'data_provider': 'none',
            'settlement_data': [],
            'status': 'no_valid_prices'
        }
    
    def get_data(self) -> Dict[str, Any]:
        """Main method to get comprehensive electricity pricing data"""
        try:
            logger.info("Fetching electricity pricing data from APXMIDP/N2EX sources")
            
            # Try today first
            today = datetime.now()
            today_data = self.get_daily_prices(today)
            
            # Try yesterday as backup
            yesterday = today - timedelta(days=1)
            yesterday_data = self.get_daily_prices(yesterday)
            
            # Try tomorrow for day-ahead prices
            tomorrow = today + timedelta(days=1)
            tomorrow_data = self.get_daily_prices(tomorrow)
            
            # Get day-ahead forecast data
            day_ahead_forecast = self.get_day_ahead_forecast()
            
            # Calculate price volatility metrics
            volatility_metrics = self._calculate_volatility_metrics(today_data, yesterday_data)
            
            # Determine primary data source
            primary_source = "APXMIDP"
            if today_data and today_data.get('data_provider') == 'N2EXMIDP':
                primary_source = "N2EX"
            elif yesterday_data and yesterday_data.get('data_provider') == 'N2EXMIDP':
                primary_source = "N2EX"
            
            return {
                'timestamp': datetime.now(pytz.UTC).isoformat(),
                'source': f'Elexon BMRS Insights ({primary_source})',
                'today': today_data,
                'yesterday': yesterday_data,
                'tomorrow': tomorrow_data,
                'day_ahead_forecast': day_ahead_forecast,
                'volatility_metrics': volatility_metrics,
                'data_quality': 'live_api',
                'note': 'Negative prices indicate periods of high renewable generation'
            }
            
        except Exception as e:
            logger.error(f"Error in electricity pricing data collection: {e}")
            raise Exception(f"Failed to collect electricity pricing data: {str(e)}")
    
    def get_day_ahead_forecast(self) -> Dict[str, Any]:
        """Get day-ahead electricity generation and demand forecast"""
        try:
            # Get forecast for today and tomorrow
            today = datetime.now()
            from_time = today.strftime("%Y-%m-%dT00:00Z")
            to_time = (today + timedelta(days=1)).strftime("%Y-%m-%dT23:59Z")
            
            params = {
                'from': from_time,
                'to': to_time,
                'format': 'json'
            }
            
            # Try to get indicated day-ahead forecast data
            forecast_endpoints = [
                '/forecast/indicated/day-ahead',
                '/forecast/generation/wind-and-solar/day-ahead',
                '/forecast/demand/day-ahead'
            ]
            
            forecast_data = {}
            
            for endpoint in forecast_endpoints:
                try:
                    data = self._make_request(endpoint, params)
                    if data and data.get('data'):
                        endpoint_key = endpoint.split('/')[-2]  # Extract key from endpoint
                        forecast_data[endpoint_key] = data['data']
                        logger.info(f"Retrieved forecast data from {endpoint}")
                except Exception as e:
                    logger.warning(f"Could not retrieve forecast from {endpoint}: {e}")
            
            return {
                'timestamp': datetime.now(pytz.UTC).isoformat(),
                'forecast_date': today.strftime('%Y-%m-%d'),
                'data': forecast_data,
                'status': 'success' if forecast_data else 'no_data'
            }
            
        except Exception as e:
            logger.error(f"Error fetching day-ahead forecast: {e}")
            return {
                'timestamp': datetime.now(pytz.UTC).isoformat(),
                'forecast_date': today.strftime('%Y-%m-%d'),
                'data': {},
                'status': 'error',
                'error': str(e)
            }
    
    def _calculate_volatility_metrics(self, today_data: Dict[str, Any], yesterday_data: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate price volatility metrics"""
        metrics = {
            'price_change_daily': None,
            'price_change_percentage': None,
            'intraday_volatility': None,
            'price_trend': None
        }
        
        try:
            if today_data and today_data.get('average_price') and yesterday_data and yesterday_data.get('average_price'):
                today_avg = today_data['average_price']
                yesterday_avg = yesterday_data['average_price']
                
                # Daily price change
                price_change = today_avg - yesterday_avg
                metrics['price_change_daily'] = round(price_change, 2)
                
                # Percentage change
                if yesterday_avg != 0:
                    percentage_change = (price_change / yesterday_avg) * 100
                    metrics['price_change_percentage'] = round(percentage_change, 2)
                
                # Price trend
                if abs(price_change) < 5:
                    metrics['price_trend'] = 'stable'
                elif price_change > 0:
                    metrics['price_trend'] = 'increasing'
                else:
                    metrics['price_trend'] = 'decreasing'
                
                # Intraday volatility (price spread)
                if today_data.get('max_price') and today_data.get('min_price'):
                    volatility = today_data['max_price'] - today_data['min_price']
                    metrics['intraday_volatility'] = round(volatility, 2)
        
        except Exception as e:
            logger.warning(f"Error calculating volatility metrics: {e}")
        
        return metrics

# Maintain backward compatibility with existing function-based API
def get_n2ex_pricing():
    """Fetch electricity pricing data from Elexon BMRS API - backward compatible wrapper"""
    try:
        collector = N2EXPricingCollector()
        data = collector.get_data()
        
        logger.info("Successfully fetched electricity pricing data")
        return data
        
    except Exception as e:
        logger.error(f"Error fetching electricity pricing data: {e}")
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