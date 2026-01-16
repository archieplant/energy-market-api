"""ENTSOG Transparency Platform API integration for UK gas flows

Note: Since Brexit (Jan 2022), UK TSOs no longer publish to ENTSOG.
We now query Gassco (Norwegian operator) exit flows to UK terminals instead.
"""
import requests
from datetime import datetime, timedelta
import pytz
import logging
from config.settings import settings

logger = logging.getLogger(__name__)

# Conversion factor: kWh/d to mcm/d (assumes ~10.55 kWh/m³ GCV)
KWH_TO_MCM = 10_550_000

# UK terminal point labels in ENTSOG (Gassco exit points)
UK_NORWEGIAN_POINTS = ['fergus', 'easington']


def get_entsog_flow_data():
    """Fetch UK gas entry flows from ENTSOG via Gassco exports"""
    try:
        logger.info("Fetching UK gas flow data from ENTSOG (via Gassco exits)")

        # Query last 5 days (ENTSOG has ~1-2 day lag)
        today = datetime.now()
        five_days_ago = (today - timedelta(days=5)).strftime('%Y-%m-%d')
        yesterday = (today - timedelta(days=1)).strftime('%Y-%m-%d')

        # Try multiple approaches to get Gassco flow data
        gassco_uk_flows = _fetch_gassco_uk_exits(five_days_ago, yesterday)
        
        if not gassco_uk_flows:
            logger.warning("No Gassco UK exit flow data returned from ENTSOG")
            return _create_empty_response("No data available - ENTSOG may have delayed publication")

        # Process flows into structured response
        result = _process_gassco_flows(gassco_uk_flows)

        return result

    except requests.exceptions.Timeout:
        logger.error("ENTSOG API timeout")
        return _create_empty_response("ENTSOG API timeout - try again later")
    except requests.exceptions.RequestException as e:
        logger.error(f"ENTSOG API request failed: {e}")
        return _create_empty_response(f"ENTSOG API error: {str(e)}")
    except Exception as e:
        logger.error(f"Error fetching ENTSOG data: {e}")
        raise


def _fetch_gassco_uk_exits(from_date, to_date):
    """
    Fetch Gassco (Norwegian) exit flows to UK terminals.
    
    Post-Brexit, UK TSOs no longer publish to ENTSOG. We use Gassco's
    exit flow data for St Fergus and Easington terminals instead.
    
    ENTSOG API format: The extension (.json, .xml, .csv) determines the response format.
    Example: /operationaldatas.json returns JSON
    """
    logger.info(f"Querying Gassco exits from {from_date} to {to_date}")
    
    all_uk_flows = []
    
    # Try querying by specific point labels (St Fergus and Easington)
    # This is more reliable than querying by operator since we can target specific points
    point_queries = [
        {"pointLabel": "St. Fergus", "name": "St Fergus"},
        {"pointLabel": "Easington", "name": "Easington"},
        {"pointLabel": "St Fergus", "name": "St Fergus (alt)"},  # Alternative spelling
    ]
    
    for point_query in point_queries:
        try:
            # ENTSOG API: add .json extension for JSON response
            url = f"{settings.ENTSOG_BASE_URL}/operationaldatas.json"
            
            params = {
                "indicator": "Physical Flow",
                "pointLabel": point_query["pointLabel"],
                "periodType": "day",
                "from": from_date,
                "to": to_date,
                "limit": -1
            }
            
            logger.debug(f"Querying ENTSOG for {point_query['name']}: {url}")
            
            response = requests.get(
                url,
                params=params,
                timeout=settings.ENTSOG_TIMEOUT,
            )
            
            if response.status_code == 200:
                data = response.json()
                flows = data.get('operationaldatas', [])
                
                if flows:
                    logger.info(f"Retrieved {len(flows)} flow records for {point_query['name']}")
                    all_uk_flows.extend(flows)
                else:
                    logger.debug(f"No flows found for {point_query['name']}")
            else:
                logger.debug(f"Query for {point_query['name']} returned status {response.status_code}")
                
        except Exception as e:
            logger.warning(f"Failed to query {point_query['name']}: {e}")
            continue
    
    # If point-specific queries failed, try querying all Gassco exits
    if not all_uk_flows:
        logger.info("Point-specific queries returned no data, trying Gassco operator query")
        try:
            url = f"{settings.ENTSOG_BASE_URL}/operationaldatas.json"
            params = {
                "indicator": "Physical Flow",
                "operatorLabel": "Gassco",
                "directionKey": "exit",
                "periodType": "day",
                "from": from_date,
                "to": to_date,
                "limit": -1
            }
            
            response = requests.get(url, params=params, timeout=settings.ENTSOG_TIMEOUT)
            
            if response.status_code == 200:
                data = response.json()
                flows = data.get('operationaldatas', [])
                
                # Filter for UK terminals only
                for flow in flows:
                    point_label = flow.get('pointLabel', '').lower()
                    if any(uk_point in point_label for uk_point in UK_NORWEGIAN_POINTS):
                        all_uk_flows.append(flow)
                        
                logger.info(f"Retrieved {len(all_uk_flows)} UK-bound flows from Gassco operator query")
        except Exception as e:
            logger.warning(f"Gassco operator query failed: {e}")
    
    # Deduplicate flows based on point, date, and operator
    seen = set()
    unique_flows = []
    for flow in all_uk_flows:
        key = (
            flow.get('pointLabel', ''),
            flow.get('periodFrom', ''),
            flow.get('operatorKey', '')
        )
        if key not in seen:
            seen.add(key)
            unique_flows.append(flow)
    
    logger.info(f"Total unique UK-bound flow records: {len(unique_flows)}")
    return unique_flows


def _process_gassco_flows(flows):
    """Process Gassco exit flows into categorized structure for UK"""
    
    # Group flows by point and date
    by_point_date = {}
    all_dates = set()
    
    for f in flows:
        point_label = f.get('pointLabel', 'Unknown')
        date = f.get('periodFrom', '')[:10]
        value = _parse_value(f.get('value'))
        
        if date:  # Only process if we have a valid date
            all_dates.add(date)
            
            # Normalize point name
            normalized_point = _normalize_point_name(point_label)
            
            if normalized_point not in by_point_date:
                by_point_date[normalized_point] = {}
            
            # Sum values if multiple entries for same point/date
            if date in by_point_date[normalized_point]:
                by_point_date[normalized_point][date] += value
            else:
                by_point_date[normalized_point][date] = value
    
    # Get the most recent date with data
    latest_date = max(all_dates) if all_dates else None
    
    if not latest_date:
        return _create_empty_response("No dated flow data found")
    
    # Extract values for latest date, convert to mcm
    def get_mcm_for_point(point_key):
        if point_key in by_point_date:
            kwh = by_point_date[point_key].get(latest_date, 0)
            return round(kwh / KWH_TO_MCM, 2)
        return 0.0
    
    st_fergus_mcm = get_mcm_for_point('st_fergus')
    easington_mcm = get_mcm_for_point('easington')
    total_norwegian_mcm = round(st_fergus_mcm + easington_mcm, 2)
    
    result = {
        "date": latest_date,
        "norwegian_flows": {
            "st_fergus_mcm": st_fergus_mcm,
            "easington_mcm": easington_mcm,
            "total_norwegian_mcm": total_norwegian_mcm
        },
        "lng_imports": {
            "milford_haven_mcm": 0.0,
            "isle_of_grain_mcm": 0.0,
            "total_lng_mcm": 0.0,
            "note": "LNG data not available via ENTSOG post-Brexit - use National Gas API"
        },
        "total_uk_pipeline_supply_mcm": total_norwegian_mcm,
        "source": "ENTSOG Transparency Platform (Gassco exits)",
        "timestamp": datetime.now(pytz.UTC).isoformat(),
        "data_quality": "live" if total_norwegian_mcm > 0 else "no_data",
        "notes": {
            "methodology": "Data sourced from Gassco (Norwegian TSO) exit flows to UK terminals",
            "brexit_impact": "UK TSOs no longer publish to ENTSOG since Jan 2022",
            "lng_alternative": "For LNG imports, query National Gas API directly"
        }
    }
    
    # Add historical context if we have multiple dates
    if len(all_dates) > 1:
        sorted_dates = sorted(all_dates, reverse=True)
        if len(sorted_dates) >= 2:
            prev_date = sorted_dates[1]
            prev_st_fergus = by_point_date.get('st_fergus', {}).get(prev_date, 0) / KWH_TO_MCM
            prev_easington = by_point_date.get('easington', {}).get(prev_date, 0) / KWH_TO_MCM
            prev_total = prev_st_fergus + prev_easington
            
            result["previous_day"] = {
                "date": prev_date,
                "total_norwegian_mcm": round(prev_total, 2),
                "day_on_day_change_mcm": round(total_norwegian_mcm - prev_total, 2)
            }
    
    return result


def _normalize_point_name(point_label):
    """Normalize point labels to standard keys"""
    point_lower = point_label.lower()
    
    if 'fergus' in point_lower:
        return 'st_fergus'
    elif 'easington' in point_lower:
        return 'easington'
    else:
        return point_lower.replace(' ', '_').replace('.', '')


def _parse_value(value):
    """Safely parse flow value to float"""
    try:
        return float(value) if value else 0.0
    except (ValueError, TypeError):
        return 0.0


def _create_empty_response(error_message):
    """Create a structured empty response when data is unavailable"""
    return {
        "date": None,
        "norwegian_flows": {
            "st_fergus_mcm": 0.0,
            "easington_mcm": 0.0,
            "total_norwegian_mcm": 0.0
        },
        "lng_imports": {
            "milford_haven_mcm": 0.0,
            "isle_of_grain_mcm": 0.0,
            "total_lng_mcm": 0.0,
        },
        "total_uk_pipeline_supply_mcm": 0.0,
        "source": "ENTSOG Transparency Platform",
        "timestamp": datetime.now(pytz.UTC).isoformat(),
        "data_quality": "unavailable",
        "error": error_message
    }
