import logging
from functools import wraps
from flask import jsonify
from api.responses import create_response

logger = logging.getLogger(__name__)

class EnergyDataError(Exception):
    """Base exception for energy data collection errors"""
    pass

class APIKeyError(EnergyDataError):
    """Raised when API key is missing or invalid"""
    pass

class DataSourceError(EnergyDataError):
    """Raised when a data source is unavailable or returns invalid data"""
    pass

class ScrapingError(EnergyDataError):
    """Raised when web scraping fails"""
    pass

def handle_api_errors(f):
    """Decorator to handle common API errors"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        try:
            return f(*args, **kwargs)
        except APIKeyError as e:
            logger.error(f"API Key error in {f.__name__}: {e}")
            return create_response(success=False, error=f"API configuration error: {str(e)}", status_code=401)
        except DataSourceError as e:
            logger.error(f"Data source error in {f.__name__}: {e}")
            return create_response(success=False, error=f"Data source unavailable: {str(e)}", status_code=503)
        except ScrapingError as e:
            logger.error(f"Scraping error in {f.__name__}: {e}")
            return create_response(success=False, error=f"Web scraping failed: {str(e)}", status_code=502)
        except Exception as e:
            logger.error(f"Unexpected error in {f.__name__}: {e}")
            return create_response(success=False, error="Internal server error", status_code=500)
    
    return decorated_function

def log_data_source_status(source_name, success, error=None):
    """Log the status of data source calls"""
    if success:
        logger.info(f"✓ {source_name}: Data retrieved successfully")
    else:
        logger.warning(f"✗ {source_name}: {error}")