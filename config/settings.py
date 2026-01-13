import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    # API Keys
    WEATHER_API_KEY = os.getenv('WEATHER_API_KEY')
    AGSI_API_KEY = os.getenv('AGSI_API_KEY')
    ENERGY_DASHBOARD_API_KEY = os.getenv('ENERGY_DASHBOARD_API_KEY')
    
    # Flask Configuration
    PORT = int(os.getenv('PORT', 5000))
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    
    # Request Configuration
    REQUEST_TIMEOUT = int(os.getenv('REQUEST_TIMEOUT', 10))
    MAX_WORKERS = int(os.getenv('MAX_WORKERS', 5))
    
    # API URLs
    AGSI_EU_URL = "https://agsi.gie.eu/api/data/eu"
    GRID_URL = "https://grid.iamkate.com"
    WEATHER_BASE_URL = "http://api.weatherapi.com/v1"
    N2EX_BASE_URL = "https://data.elexon.co.uk/bmrs/api/v1"
    N2EX_PRICING_URL = "https://data.elexon.co.uk/bmrs/api/v1/balancing/pricing/market-index"
    ENTSOG_BASE_URL = "https://transparency.entsog.eu/api/v1"

    # ENTSOG Configuration (separate timeout as API can be slow)
    ENTSOG_TIMEOUT = 60
    
    # Location Configuration
    WEATHER_LOCATION = "Manchester,UK"
    WEATHER_FORECAST_DAYS = 7

settings = Settings()