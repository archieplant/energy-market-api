import requests
from datetime import datetime
import pytz
import logging
from config.settings import settings

logger = logging.getLogger(__name__)

def get_weather_data():
    """Fetch comprehensive UK weather data focused on Manchester with detailed wind analysis"""
    try:
        if not settings.WEATHER_API_KEY:
            raise ValueError("Weather API key not configured")
        
        logger.info("Fetching comprehensive UK weather data")
        
        # Focus on Manchester as primary location
        location = settings.WEATHER_LOCATION  # "Manchester,UK"
        
        # Get current weather and forecast with hourly data
        forecast_url = f"{settings.WEATHER_BASE_URL}/forecast.json"
        forecast_params = {
            "key": settings.WEATHER_API_KEY,
            "q": location,
            "days": settings.WEATHER_FORECAST_DAYS,
            "aqi": "no",
            "alerts": "no"
        }
        
        response = requests.get(forecast_url, params=forecast_params, timeout=settings.REQUEST_TIMEOUT)
        response.raise_for_status()
        data = response.json()
        
        # Extract current conditions
        current = data['current']
        location_data = data['location']
        
        # Process today's hourly data for wind analysis
        today_hourly = data['forecast']['forecastday'][0]['hour']
        hourly_wind_speeds = [hour['wind_kph'] for hour in today_hourly]
        hourly_temps = [hour['temp_c'] for hour in today_hourly]
        
        # Calculate today's statistics
        today_stats = {
            'high_temp': max(hourly_temps),
            'low_temp': min(hourly_temps),
            'avg_temp': round(sum(hourly_temps) / len(hourly_temps), 1),
            'current_temp': current['temp_c'],
            'high_wind_speed': max(hourly_wind_speeds),
            'low_wind_speed': min(hourly_wind_speeds),
            'avg_wind_speed': round(sum(hourly_wind_speeds) / len(hourly_wind_speeds), 1),
            'current_wind_speed': current['wind_kph'],
            'conditions': current['condition']['text'],
            'conditions_code': current['condition']['code'],
            'day_overview': _get_day_overview(data['forecast']['forecastday'][0])
        }
        
        # Process hourly wind data for energy correlation
        wind_analysis = {
            'hourly_wind_speeds': [
                {
                    'hour': hour['time'].split(' ')[1],
                    'wind_kph': hour['wind_kph'],
                    'wind_direction': hour['wind_dir'],
                    'gust_kph': hour['gust_kph']
                }
                for hour in today_hourly[::3]  # Every 3 hours for conciseness
            ],
            'wind_variability': round(max(hourly_wind_speeds) - min(hourly_wind_speeds), 1),
            'strong_wind_hours': sum(1 for speed in hourly_wind_speeds if speed > 30),
            'calm_hours': sum(1 for speed in hourly_wind_speeds if speed < 10)
        }
        
        # Process 7-day forecast with wind and temperature analysis
        forecast_days = []
        weekly_stats = {
            'avg_temps': [],
            'avg_winds': [],
            'conditions_summary': {}
        }
        
        for day in data['forecast']['forecastday']:
            day_data = day['day']
            date_obj = datetime.strptime(day['date'], '%Y-%m-%d')
            
            # Collect stats for weekly analysis
            weekly_stats['avg_temps'].append(day_data['avgtemp_c'])
            weekly_stats['avg_winds'].append(day_data['maxwind_kph'])
            
            # Count conditions
            condition = day_data['condition']['text']
            weekly_stats['conditions_summary'][condition] = weekly_stats['conditions_summary'].get(condition, 0) + 1
            
            forecast_day = {
                "date": day["date"],
                "day_name": date_obj.strftime('%A'),
                "avg_temperature": day_data["avgtemp_c"],
                "min_temperature": day_data["mintemp_c"],
                "max_temperature": day_data["maxtemp_c"],
                "avg_wind_speed": day_data["maxwind_kph"],
                "max_wind_speed": max(hour['wind_kph'] for hour in day['hour']) if day.get('hour') else day_data["maxwind_kph"],
                "condition": condition,
                "chance_of_rain": day_data["daily_chance_of_rain"],
                "day_overview": _get_day_overview(day)
            }
            forecast_days.append(forecast_day)
        
        # Calculate seasonal analysis for Manchester
        seasonal_averages = {
            'january': 4.0, 'february': 4.5, 'march': 7.0, 'april': 9.5,
            'may': 13.0, 'june': 16.0, 'july': 18.5, 'august': 18.0,
            'september': 15.0, 'october': 11.5, 'november': 7.0, 'december': 5.0
        }
        
        current_month = datetime.now(pytz.UTC).strftime('%B').lower()
        seasonal_temp = seasonal_averages.get(current_month, 10.0)
        
        # Calculate weekly averages and compare to seasonal norms
        week_avg_temp = round(sum(weekly_stats['avg_temps']) / len(weekly_stats['avg_temps']), 1) if weekly_stats['avg_temps'] else None
        week_avg_wind = round(sum(weekly_stats['avg_winds']) / len(weekly_stats['avg_winds']), 1) if weekly_stats['avg_winds'] else None
        
        # Determine most common condition for the week
        most_common_condition = max(weekly_stats['conditions_summary'], key=weekly_stats['conditions_summary'].get) if weekly_stats['conditions_summary'] else "unknown"
        
        # Build comprehensive response focused on Manchester
        weather_response = {
            "location": {
                "name": location_data['name'],
                "region": location_data['region'],
                "country": location_data['country']
            },
            "current": {
                "temperature": current['temp_c'],
                "feels_like": current['feelslike_c'],
                "wind_speed": current['wind_kph'],
                "wind_direction": current['wind_dir'],
                "conditions": current['condition']['text'],
                "humidity": current['humidity'],
                "pressure": current['pressure_mb']
            },
            "today": today_stats,
            "wind_analysis": wind_analysis,
            "seven_day_forecast": forecast_days,
            "weekly_summary": {
                "avg_temperature": week_avg_temp,
                "avg_wind_speed": week_avg_wind,
                "dominant_conditions": most_common_condition,
                "conditions_breakdown": weekly_stats['conditions_summary']
            },
            "seasonal_analysis": {
                "current_month": current_month,
                "seasonal_average_temp": seasonal_temp,
                "current_vs_seasonal": round(today_stats['current_temp'] - seasonal_temp, 1) if today_stats['current_temp'] else None,
                "week_vs_seasonal": round(week_avg_temp - seasonal_temp, 1) if week_avg_temp else None,
                "temperature_trend": _describe_temperature_deviation(week_avg_temp - seasonal_temp) if week_avg_temp else None
            },
            "energy_correlations": {
                "wind_forecast_reliability": "high" if week_avg_wind and week_avg_wind > 20 else "moderate" if week_avg_wind and week_avg_wind > 10 else "low",
                "renewable_generation_potential": "high" if today_stats['avg_wind_speed'] > 25 else "moderate" if today_stats['avg_wind_speed'] > 15 else "low",
                "heating_demand_indicator": "high" if today_stats['current_temp'] < 5 else "moderate" if today_stats['current_temp'] < 12 else "low"
            },
            "source": "WeatherAPI.com (Manchester, UK)",
            "timestamp": datetime.now(pytz.UTC).isoformat()
        }
        
        logger.info(f"Successfully fetched weather data for Manchester - Current: {today_stats['current_temp']}°C, Wind: {today_stats['current_wind_speed']} km/h")
        return weather_response
        
    except Exception as e:
        logger.error(f"Error fetching weather data: {e}")
        raise

def _describe_temperature_deviation(deviation):
    """Provide textual description of temperature deviation"""
    if deviation is None:
        return None
        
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

def _get_day_overview(day):
    """Generate a concise day overview from forecast data"""
    try:
        day_data = day['day']
        condition = day_data['condition']['text'].lower()
        wind_speed = day_data['maxwind_kph']
        rain_chance = day_data['daily_chance_of_rain']
        
        # Categorize conditions
        if 'rain' in condition or 'drizzle' in condition or 'shower' in condition:
            weather_type = "rainy"
        elif 'sun' in condition or 'clear' in condition:
            weather_type = "sunny"
        elif 'cloud' in condition or 'overcast' in condition:
            weather_type = "cloudy"
        elif 'wind' in condition:
            weather_type = "windy"
        else:
            weather_type = condition.split()[0] if condition else "mixed"
        
        # Add wind description if significant
        if wind_speed > 25:
            if weather_type != "windy":
                weather_type = f"{weather_type} and windy"
        elif wind_speed > 15:
            if weather_type != "windy":
                weather_type = f"{weather_type} with moderate winds"
        
        # Add rain chance if significant and not already rainy
        if rain_chance > 70 and "rainy" not in weather_type:
            weather_type = f"{weather_type} with high rain chance"
        elif rain_chance > 40 and "rainy" not in weather_type:
            weather_type = f"{weather_type} with possible showers"
        
        return weather_type.capitalize()
        
    except Exception as e:
        logger.warning(f"Error generating day overview: {e}")
        return "Mixed conditions"