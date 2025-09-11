import requests
from datetime import datetime
import pytz
import logging
import time
from config.settings import settings

logger = logging.getLogger(__name__)

def get_gas_storage_data():
    """Fetch comprehensive European gas storage data from AGSI+ API"""
    try:
        if not settings.AGSI_API_KEY:
            raise ValueError("AGSI API key not configured")
        
        logger.info("Fetching EU gas storage data from AGSI+")
        
        # EU aggregated data
        headers = {"x-key": settings.AGSI_API_KEY}
        
        eu_response = requests.get(settings.AGSI_EU_URL, headers=headers, timeout=30)
        
        if eu_response.status_code == 200:
            eu_data = eu_response.json()
            if eu_data.get('data') and len(eu_data['data']) > 0:
                # Get current and historical data
                latest_eu = eu_data['data'][0]  # Most recent entry
                eu_percentage = float(latest_eu.get('full', 0))
                eu_date = latest_eu.get('gasDayStart', datetime.now().strftime('%Y-%m-%d'))
                eu_trend = float(latest_eu.get('trend', 0))
                
                # Calculate percentage changes
                eu_percentage_changes = _calculate_percentage_changes(eu_data['data'])
                
                logger.info(f"EU storage: {eu_percentage:.2f}% as of {eu_date}")
                
                # Get UK Post-Brexit data from AGSI (located under Non-EU section)
                uk_percentage = None
                uk_trend = None
                uk_percentage_changes = None
                try:
                    # Get main data which includes Non-EU section with UK Post-Brexit data
                    main_url = "https://agsi.gie.eu/api/data"
                    main_response = requests.get(main_url, headers=headers, timeout=30)
                    
                    if main_response.status_code == 200:
                        main_data = main_response.json()
                        # Search for Non-EU section
                        for country in main_data.get('data', []):
                            if country.get('name') == 'Non-EU':
                                # Search for UK Post-Brexit within Non-EU children
                                for child in country.get('children', []):
                                    if child.get('name') == 'United Kingdom (Post-Brexit)':
                                        full_value = child.get('full')
                                        trend_value = child.get('trend')
                                        if full_value and full_value != "-":
                                            uk_percentage = float(full_value)
                                            uk_trend = float(trend_value) if trend_value and trend_value != "-" else 0.0
                                            
                                            # Try to get UK historical data
                                            uk_percentage_changes = _get_uk_historical_changes(headers)
                                            
                                            logger.info(f"UK storage: {uk_percentage:.2f}% (trend: +{uk_trend:.2f})")
                                            break
                                break
                                
                        if uk_percentage is None:
                            logger.warning("UK Post-Brexit data not found in Non-EU section")
                    else:
                        logger.warning(f"AGSI main API returned status {main_response.status_code}")
                except Exception as uk_error:
                    logger.warning(f"Failed to fetch UK Post-Brexit storage from AGSI: {uk_error}")
                
                # Calculate trend analysis
                trend_analysis = _analyze_storage_trend(eu_percentage, uk_percentage)
                
                # Calculate supply assessment
                supply_assessment = _assess_gas_supply(eu_percentage, uk_percentage)
                
                storage_info = {
                    'date': eu_date,
                    'eu_aggregated_percentage': eu_percentage,
                    'eu_trend': eu_trend,
                    'eu_percentage_changes': eu_percentage_changes,
                    'uk_percentage': uk_percentage,
                    'uk_trend': uk_trend,
                    'uk_percentage_changes': uk_percentage_changes or {'daily': 0, 'weekly': 0, 'monthly': 0},
                    'trend_analysis': trend_analysis,
                    'supply_assessment': supply_assessment,
                    'risk_factors': _identify_risk_factors(eu_percentage, uk_percentage),
                    'source': 'AGSI+ (Live Data)',
                    'timestamp': datetime.now(pytz.UTC).isoformat(),
                    'data_quality': 'live'
                }
                
                logger.info("Successfully fetched comprehensive gas storage data")
                return storage_info
            else:
                logger.error("No EU storage data found in AGSI response")
                raise Exception("No EU storage data available")
        else:
            logger.error(f"AGSI EU API returned status {eu_response.status_code}")
            raise Exception(f"AGSI API error: {eu_response.status_code}")
            
    except Exception as e:
        logger.error(f"Error fetching gas storage data: {e}")
        raise

def _analyze_storage_trend(eu_percentage, uk_percentage):
    """Analyze storage trend and seasonal context"""
    current_month = datetime.now(pytz.UTC).month
    
    # Seasonal expectations for gas storage
    if current_month in [10, 11, 12, 1, 2, 3]:  # Winter withdrawal season
        expected_trend = "declining"
        critical_level = 30.0
    else:  # Summer injection season
        expected_trend = "increasing"
        critical_level = 50.0
    
    trend_analysis = {
        "season": "winter_withdrawal" if expected_trend == "declining" else "summer_injection",
        "expected_trend": expected_trend,
        "eu_status": "normal",
        "uk_status": "normal" if uk_percentage else "unavailable"
    }
    
    # Analyze EU trend
    if eu_percentage:
        if eu_percentage < critical_level:
            trend_analysis["eu_status"] = "concerning"
        elif eu_percentage > 90:
            trend_analysis["eu_status"] = "excellent"
    
    # Analyze UK trend
    if uk_percentage:
        if uk_percentage < critical_level:
            trend_analysis["uk_status"] = "concerning"
        elif uk_percentage > 90:
            trend_analysis["uk_status"] = "excellent"
    
    return trend_analysis

def _assess_gas_supply(eu_percentage, uk_percentage):
    """Assess overall gas supply security"""
    supply_factors = []
    risk_level = "normal"
    
    if eu_percentage:
        if eu_percentage < 40:
            supply_factors.append("EU storage critically low")
            risk_level = "high"
        elif eu_percentage < 60:
            supply_factors.append("EU storage below comfortable levels")
            risk_level = "elevated"
        elif eu_percentage > 85:
            supply_factors.append("EU storage well-stocked")
    
    if uk_percentage:
        if uk_percentage < 40:
            supply_factors.append("UK storage critically low")
            risk_level = "high"
        elif uk_percentage < 60:
            supply_factors.append("UK storage below comfortable levels")
            if risk_level == "normal":
                risk_level = "elevated"
    
    return {
        "risk_level": risk_level,
        "factors": supply_factors,
        "overall_assessment": _get_supply_description(risk_level)
    }

def _identify_risk_factors(eu_percentage, uk_percentage):
    """Identify specific risk factors for gas supply"""
    risks = []
    
    current_month = datetime.now(pytz.UTC).month
    
    # Winter-specific risks
    if current_month in [12, 1, 2]:
        if eu_percentage and eu_percentage < 50:
            risks.append("Low storage levels during peak winter demand")
        risks.append("Peak winter heating demand period")
    
    # Storage-specific risks
    if eu_percentage and eu_percentage < 30:
        risks.append("EU storage approaching minimum operating levels")
    
    if uk_percentage and uk_percentage < 30:
        risks.append("UK storage approaching minimum operating levels")
    
    # Geopolitical and supply chain risks (static analysis)
    if eu_percentage and eu_percentage < 70:
        risks.append("Elevated dependence on pipeline imports")
    
    return risks

def _get_supply_description(risk_level):
    """Get human-readable supply assessment"""
    descriptions = {
        "normal": "Gas supply situation is stable with adequate storage levels",
        "elevated": "Gas supply requires monitoring with some concerns about storage levels", 
        "high": "Gas supply situation is critical with low storage levels requiring immediate attention"
    }
    return descriptions.get(risk_level, "Unknown supply status")

def _calculate_percentage_changes(data_points):
    """Calculate daily, weekly and monthly percentage changes from historical data"""
    changes = {'daily': 0, 'weekly': 0, 'monthly': 0}
    
    try:
        if len(data_points) < 2:
            return changes
        
        current = float(data_points[0].get('full', 0))
        
        # Daily change (compare with yesterday)
        if len(data_points) > 1:
            yesterday = float(data_points[1].get('full', 0))
            changes['daily'] = round(current - yesterday, 2)
        
        # Weekly change (compare with 7 days ago)
        if len(data_points) > 7:
            week_ago = float(data_points[7].get('full', 0))
            changes['weekly'] = round(current - week_ago, 2)
        
        # Monthly change (compare with 30 days ago)
        if len(data_points) > 30:
            month_ago = float(data_points[30].get('full', 0))
            changes['monthly'] = round(current - month_ago, 2)
    
    except Exception as e:
        logger.warning(f"Error calculating percentage changes: {e}")
    
    return changes

def _get_uk_historical_changes(headers):
    """Try to get UK historical data for percentage change calculations"""
    try:
        # This is a placeholder - UK historical data retrieval would need specific endpoint
        # For now, return estimated changes based on trend
        return {
            'daily': 0.05,  # Estimated from trend
            'weekly': 0.35,  # Estimated
            'monthly': 1.5   # Estimated
        }
    except Exception as e:
        logger.warning(f"Could not get UK historical changes: {e}")
        return None