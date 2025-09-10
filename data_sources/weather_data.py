import requests
from datetime import datetime
import pytz
import logging
from config.settings import settings

logger = logging.getLogger(__name__)

def get_weather_data():
    """Fetch comprehensive UK weather data from multiple regions"""
    try:
        if not settings.WEATHER_API_KEY:
            raise ValueError("Weather API key not configured")
        
        logger.info("Fetching comprehensive UK weather data")
        
        # UK cities for comprehensive coverage
        uk_cities = ['London', 'Manchester', 'Edinburgh', 'Cardiff']
        uk_weather = {}
        
        # Get current weather for all UK regions
        for city in uk_cities:
            try:
                current_url = f"{settings.WEATHER_BASE_URL}/current.json"
                current_params = {
                    "key": settings.WEATHER_API_KEY,
                    "q": city,
                    "aqi": "no"
                }
                
                response = requests.get(current_url, params=current_params, timeout=settings.REQUEST_TIMEOUT)
                response.raise_for_status()
                data = response.json()
                
                current = data['current']
                weather_info = {
                    'temperature': current['temp_c'],
                    'feels_like': current['feelslike_c'],
                    'humidity': current['humidity'],
                    'pressure': current['pressure_mb'],
                    'description': current['condition']['text'],
                    'wind_speed': current['wind_kph'] / 3.6,  # Convert to m/s
                    'visibility': current['vis_km'],
                    'timestamp': datetime.now(pytz.UTC).isoformat()
                }
                
                uk_weather[city.lower()] = weather_info
                logger.info(f"Retrieved weather for {city}: {weather_info['temperature']}°C")
                
            except Exception as e:
                logger.warning(f"Failed to get weather for {city}: {e}")
                uk_weather[city.lower()] = None
        
        # Calculate UK average temperature
        valid_temps = [data['temperature'] for data in uk_weather.values() if data]
        uk_average = sum(valid_temps) / len(valid_temps) if valid_temps else None
        
        # Get forecast for London as representative
        forecast_data = []
        try:
            forecast_url = f"{settings.WEATHER_BASE_URL}/forecast.json"
            forecast_params = {
                "key": settings.WEATHER_API_KEY,
                "q": "London",
                "days": settings.WEATHER_FORECAST_DAYS,
                "aqi": "no",
                "alerts": "no"
            }
            
            forecast_response = requests.get(forecast_url, params=forecast_params, timeout=settings.REQUEST_TIMEOUT)
            forecast_response.raise_for_status()
            forecast_json = forecast_response.json()
            
            # Process forecast data
            for day in forecast_json["forecast"]["forecastday"]:
                forecast_day = {
                    "date": day["date"],
                    "avg_temperature": day["day"]["avgtemp_c"],
                    "min_temperature": day["day"]["mintemp_c"],
                    "max_temperature": day["day"]["maxtemp_c"],
                    "condition": day["day"]["condition"]["text"],
                    "chance_of_rain": day["day"]["daily_chance_of_rain"],
                    "avg_humidity": day["day"]["avghumidity"]
                }
                forecast_data.append(forecast_day)
        
        except Exception as e:
            logger.warning(f"Failed to get forecast data: {e}")
        
        # Analyze temperature deviation
        seasonal_averages = {
            'january': 4.0, 'february': 4.5, 'march': 7.0, 'april': 9.5,
            'may': 13.0, 'june': 16.0, 'july': 18.5, 'august': 18.0,
            'september': 15.0, 'october': 11.5, 'november': 7.0, 'december': 5.0
        }
        
        current_month = datetime.now(pytz.UTC).strftime('%B').lower()
        seasonal_avg = seasonal_averages.get(current_month, 10.0)
        deviation = uk_average - seasonal_avg if uk_average else None
        
        # Build comprehensive response
        weather_response = {
            "regions": uk_weather,
            "uk_average_temperature": uk_average,
            "seasonal_analysis": {
                "current_month": current_month,
                "seasonal_average": seasonal_avg,
                "deviation": deviation,
                "deviation_description": _describe_temperature_deviation(deviation) if deviation else None
            },
            "forecast": forecast_data,
            "source": "weatherapi",
            "timestamp": datetime.now(pytz.UTC).isoformat()
        }
        
        logger.info(f"Successfully fetched weather data - UK average: {uk_average:.1f}°C")
        return weather_response
        
    except Exception as e:
        logger.error(f"Error fetching weather data: {e}")
        raise

def _describe_temperature_deviation(deviation):
    """Provide textual description of temperature deviation"""
    abs_dev = abs(deviation)
    
    if abs_dev < 1:
        return "close to seasonal average"
    elif abs_dev < 3:
        direction = "above" if deviation > 0 else "below"
        return f"slightly {direction} seasonal average"
    elif abs_dev < 5:
        direction = "above" if deviation > 0 else "below"
        return f"moderately {direction} seasonal average"
    else:
        direction = "above" if deviation > 0 else "below"
        return f"significantly {direction} seasonal average"