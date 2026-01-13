from flask import Flask
from concurrent.futures import ThreadPoolExecutor
import logging

from data_sources import energy_dashboard
from data_sources import grid_scraper
from data_sources.gas_data import get_gas_storage_data
from data_sources.weather_data import get_weather_data
from data_sources.n2ex_pricing import get_n2ex_pricing
from data_sources.entsog_data import get_entsog_flow_data
from api.responses import create_response, handle_data_source_error, format_market_data
from config.settings import settings

logger = logging.getLogger(__name__)

def register_routes(app: Flask):
    """Register all API routes with the Flask app"""
    
    @app.route('/health', methods=['GET'])
    def health_check():
        """Health check endpoint"""
        return create_response(data={"status": "healthy", "service": "Energy Market API"})

    @app.route('/market-data', methods=['GET'])
    def get_market_data():
        """Get combined data from all sources concurrently"""
        try:
            with ThreadPoolExecutor(max_workers=settings.MAX_WORKERS) as executor:
                # Submit all tasks concurrently
                grid_future = executor.submit(_safe_get_grid_data)
                gas_future = executor.submit(_safe_get_gas_data)
                weather_future = executor.submit(_safe_get_weather_data)
                pricing_future = executor.submit(_safe_get_pricing_data)
                entsog_future = executor.submit(_safe_get_entsog_data)

                # Collect results
                grid_result = grid_future.result()
                gas_result = gas_future.result()
                weather_result = weather_future.result()
                pricing_result = pricing_future.result()
                entsog_result = entsog_future.result()

                combined_data = format_market_data(
                    grid_result, gas_result, weather_result, pricing_result, entsog_result
                )
            
            return create_response(data=combined_data)
            
        except Exception as e:
            logger.error(f"Error fetching combined market data: {e}")
            return create_response(success=False, error=str(e), status_code=500)

    @app.route('/grid', methods=['GET'])
    def get_grid():
        """Get UK electricity grid data"""
        try:
            # Try Energy Dashboard API first
            try:
                logger.info("Fetching grid data from Energy Dashboard API")
                data = energy_dashboard.get_grid_data()
            except Exception as e:
                logger.warning(f"Energy Dashboard API failed: {e}, falling back to Iamkate scraper")
                # Fallback to Iamkate scraper
                data = grid_scraper.get_grid_data()
            return create_response(data=data)
        except Exception as e:
            return create_response(success=False, error=str(e), status_code=500)

    @app.route('/gas-storage', methods=['GET'])
    def get_gas_storage():
        """Get European gas storage data"""
        try:
            data = get_gas_storage_data()
            return create_response(data=data)
        except Exception as e:
            return create_response(success=False, error=str(e), status_code=500)

    @app.route('/weather', methods=['GET'])
    def get_weather():
        """Get UK weather conditions with 7-day forecast"""
        try:
            data = get_weather_data()
            return create_response(data=data)
        except Exception as e:
            return create_response(success=False, error=str(e), status_code=500)

    @app.route('/n2ex-pricing', methods=['GET'])
    def get_n2ex_pricing_endpoint():
        """Get electricity pricing data"""
        try:
            data = get_n2ex_pricing()
            return create_response(data=data)
        except Exception as e:
            return create_response(success=False, error=str(e), status_code=500)

    @app.route('/entsog', methods=['GET'])
    def get_entsog():
        """Get ENTSOG gas flow data for UK entry points"""
        try:
            data = get_entsog_flow_data()
            return create_response(data=data)
        except Exception as e:
            return create_response(success=False, error=str(e), status_code=500)

    @app.errorhandler(404)
    def not_found(error):
        return create_response(success=False, error="Endpoint not found", status_code=404)

    @app.errorhandler(500)
    def internal_error(error):
        return create_response(success=False, error="Internal server error", status_code=500)


def _safe_get_grid_data():
    """Safely get grid data with fallback to Iamkate scraper"""
    # Try Energy Dashboard API first
    try:
        logger.info("Fetching grid data from Energy Dashboard API")
        return energy_dashboard.get_grid_data()
    except Exception as e:
        logger.warning(f"Energy Dashboard API failed: {e}, falling back to Iamkate scraper")
        # Fallback to Iamkate scraper
        try:
            return grid_scraper.get_grid_data()
        except Exception as scraper_error:
            # If both fail, return the Energy Dashboard error as it's the primary source
            return handle_data_source_error("energy_dashboard", e)

def _safe_get_gas_data():
    """Safely get gas data with error handling"""
    try:
        return get_gas_storage_data()
    except Exception as e:
        return handle_data_source_error("gas_data", e)

def _safe_get_weather_data():
    """Safely get weather data with error handling"""
    try:
        return get_weather_data()
    except Exception as e:
        return handle_data_source_error("weather_data", e)

def _safe_get_pricing_data():
    """Safely get pricing data with error handling"""
    try:
        return get_n2ex_pricing()
    except Exception as e:
        return handle_data_source_error("n2ex_pricing", e)


def _safe_get_entsog_data():
    """Safely get ENTSOG data with error handling"""
    try:
        return get_entsog_flow_data()
    except Exception as e:
        return handle_data_source_error("entsog", e)