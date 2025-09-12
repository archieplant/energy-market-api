from datetime import datetime
from flask import jsonify
import pytz
import logging

logger = logging.getLogger(__name__)

def create_response(success=True, data=None, error=None, status_code=200):
    """Create consistent API response format"""
    response = {
        "success": success,
        "timestamp": datetime.now(pytz.UTC).isoformat()
    }
    
    if success:
        response["data"] = data or {}
    else:
        response["error"] = error or "Unknown error"
    
    return jsonify(response), status_code

def handle_data_source_error(source_name, error):
    """Handle errors from data sources consistently"""
    error_msg = str(error)
    logger.error(f"Error in {source_name}: {error_msg}")
    return {"error": error_msg}

def format_market_data(grid_data, gas_data, weather_data, pricing_data):
    """Format combined market data response"""
    # Determine grid data source from response
    grid_source = "grid.iamkate.com"
    if isinstance(grid_data, dict) and grid_data.get('source') == 'energydashboard.co.uk':
        grid_source = "Energy Dashboard API"
    
    return {
        "grid": grid_data,
        "gas_storage": gas_data,
        "weather": weather_data,
        "electricity_pricing": pricing_data,
        "data_sources": {
            "grid": grid_source,
            "gas_storage": "AGSI+ API",
            "weather": "WeatherAPI.com",
            "electricity_pricing": "Elexon BMRS API"
        }
    }