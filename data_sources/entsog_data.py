"""ENTSOG Transparency Platform API integration for UK gas flows"""
import requests
from datetime import datetime, timedelta
import pytz
import logging
from config.settings import settings

logger = logging.getLogger(__name__)

# Conversion factor: kWh/d to mcm/d (assumes ~10.55 kWh/m³ GCV)
KWH_TO_MCM = 10_550_000


def get_entsog_flow_data():
    """Fetch UK gas entry flows from ENTSOG"""
    try:
        logger.info("Fetching UK gas flow data from ENTSOG")

        # Query last 3 days (ENTSOG has ~1 day lag)
        yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        three_days_ago = (datetime.now() - timedelta(days=3)).strftime('%Y-%m-%d')

        # Fetch UK National Gas TSO entry flows
        uk_flows = _fetch_uk_entry_flows(three_days_ago, yesterday)

        # Fetch Gassco exports for verification (non-blocking if fails)
        gassco_flows = _fetch_gassco_exports(three_days_ago, yesterday)

        # Process and categorize flows
        result = _process_flows(uk_flows, gassco_flows)

        return result

    except Exception as e:
        logger.error(f"Error fetching ENTSOG data: {e}")
        raise


def _fetch_uk_entry_flows(from_date, to_date):
    """Fetch physical flows for UK National Gas TSO entry points"""
    response = requests.get(
        f"{settings.ENTSOG_BASE_URL}/operationaldatas.json",
        params={
            "indicator": "Physical Flow",
            "operatorLabel": "National Gas TSO",
            "directionKey": "entry",
            "periodType": "day",
            "from": from_date,
            "to": to_date,
            "limit": -1
        },
        timeout=settings.ENTSOG_TIMEOUT
    )
    response.raise_for_status()
    return response.json().get('operationaldatas', [])


def _fetch_gassco_exports(from_date, to_date):
    """Fetch Gassco (Norwegian) export flows for cross-reference"""
    try:
        response = requests.get(
            f"{settings.ENTSOG_BASE_URL}/operationaldatas.json",
            params={
                "indicator": "Physical Flow",
                "operatorLabel": "Gassco",
                "directionKey": "exit",
                "periodType": "day",
                "from": from_date,
                "to": to_date,
                "limit": -1
            },
            timeout=settings.ENTSOG_TIMEOUT
        )
        response.raise_for_status()
        return response.json().get('operationaldatas', [])
    except Exception as e:
        logger.warning(f"Failed to fetch Gassco data: {e}")
        return []


def _process_flows(uk_flows, gassco_flows=None):
    """Process raw flows into categorized structure"""
    # Group UK flows by point and get latest date
    by_point = {}
    latest_date = None

    for f in uk_flows:
        point = f.get('pointLabel', 'Unknown')
        date = f.get('periodFrom', '')[:10]

        if not latest_date or date > latest_date:
            latest_date = date

        value = _parse_value(f.get('value'))

        if point not in by_point:
            by_point[point] = {}
        by_point[point][date] = value

    # Get values for latest date
    def get_latest_mcm(point_name):
        for point, dates in by_point.items():
            if point_name.lower() in point.lower():
                kwh = dates.get(latest_date, 0)
                return round(kwh / KWH_TO_MCM, 2)
        return 0.0

    # Categorize flows
    st_fergus = get_latest_mcm('fergus')
    easington = get_latest_mcm('easington')
    milford = get_latest_mcm('milford')
    grain = get_latest_mcm('grain')

    total_norwegian = st_fergus + easington
    total_lng = milford + grain

    result = {
        "date": latest_date,
        "norwegian_flows": {
            "st_fergus_mcm": st_fergus,
            "easington_mcm": easington,
            "total_norwegian_mcm": round(total_norwegian, 2)
        },
        "lng_imports": {
            "milford_haven_mcm": milford,
            "isle_of_grain_mcm": grain,
            "total_lng_mcm": round(total_lng, 2)
        },
        "total_uk_supply_mcm": round(total_norwegian + total_lng, 2),
        "source": "ENTSOG Transparency Platform",
        "timestamp": datetime.now(pytz.UTC).isoformat(),
        "data_quality": "live"
    }

    # Add Gassco export data as supplementary verification
    if gassco_flows:
        gassco_by_point = {}
        for f in gassco_flows:
            point = f.get('pointLabel', 'Unknown')
            date = f.get('periodFrom', '')[:10]
            if date == latest_date:
                value = _parse_value(f.get('value'))
                mcm = round(value / KWH_TO_MCM, 2)
                gassco_by_point[point] = mcm

        total_gassco = sum(gassco_by_point.values())
        result["gassco_exports"] = {
            "by_exit_point": gassco_by_point,
            "total_norwegian_exports_mcm": round(total_gassco, 2),
            "note": "Norwegian operator perspective (for verification)"
        }

    return result


def _parse_value(value):
    """Safely parse flow value to float"""
    try:
        return float(value) if value else 0.0
    except (ValueError, TypeError):
        return 0.0
