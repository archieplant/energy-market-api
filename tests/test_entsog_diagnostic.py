#!/usr/bin/env python3
"""
Diagnostic script to test ENTSOG API connectivity and find working endpoints.
Run this to debug ENTSOG API issues.
"""

import requests
from datetime import datetime, timedelta

BASE_URL = "https://transparency.entsog.eu/api/v1"
TIMEOUT = 30

def test_endpoint(name, url, params=None):
    """Test an ENTSOG API endpoint"""
    print(f"\n{'='*60}")
    print(f"Testing: {name}")
    print(f"URL: {url}")
    if params:
        print(f"Params: {params}")
    print(f"{'='*60}")
    
    try:
        response = requests.get(url, params=params, timeout=TIMEOUT)
        print(f"Status: {response.status_code}")
        print(f"Headers: {dict(response.headers)[:200]}...")
        
        if response.status_code == 200:
            data = response.json() if 'json' in response.headers.get('content-type', '') else response.text[:500]
            if isinstance(data, dict):
                keys = list(data.keys())
                print(f"Response keys: {keys}")
                if 'operationaldatas' in data:
                    print(f"Number of records: {len(data['operationaldatas'])}")
                    if data['operationaldatas']:
                        print(f"Sample record keys: {list(data['operationaldatas'][0].keys())}")
            else:
                print(f"Response preview: {str(data)[:300]}...")
            return True
        else:
            print(f"Response: {response.text[:500]}")
            return False
    except Exception as e:
        print(f"Error: {e}")
        return False

def main():
    print("ENTSOG API Diagnostic Tool")
    print(f"Testing at: {datetime.now()}")
    
    # Date range for queries
    yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
    five_days_ago = (datetime.now() - timedelta(days=5)).strftime('%Y-%m-%d')
    
    results = {}
    
    # Test 1: Basic connectivity - operators list
    results['operators'] = test_endpoint(
        "Operators List",
        f"{BASE_URL}/operators.json",
        {"limit": 10}
    )
    
    # Test 2: Connection points
    results['connection_points'] = test_endpoint(
        "Connection Points",
        f"{BASE_URL}/connectionpoints.json",
        {"limit": 10}
    )
    
    # Test 3: Operator point directions (to find correct keys)
    results['opd'] = test_endpoint(
        "Operator Point Directions (Gassco)",
        f"{BASE_URL}/operatorpointdirections.json",
        {"operatorLabel": "Gassco", "limit": 20}
    )
    
    # Test 4: Operational data - Physical Flow with Gassco
    results['flow_gassco'] = test_endpoint(
        "Physical Flow - Gassco",
        f"{BASE_URL}/operationaldatas.json",
        {
            "indicator": "Physical Flow",
            "operatorLabel": "Gassco",
            "periodType": "day",
            "from": five_days_ago,
            "to": yesterday,
            "limit": 10
        }
    )
    
    # Test 5: Physical Flow by point label
    results['flow_fergus'] = test_endpoint(
        "Physical Flow - St Fergus point",
        f"{BASE_URL}/operationaldatas.json",
        {
            "indicator": "Physical Flow",
            "pointLabel": "St. Fergus",
            "periodType": "day",
            "from": five_days_ago,
            "to": yesterday,
            "limit": 10
        }
    )
    
    # Test 6: Try without extension (some APIs prefer this)
    results['flow_no_ext'] = test_endpoint(
        "Physical Flow - No extension",
        f"{BASE_URL}/operationaldatas",
        {
            "indicator": "Physical Flow",
            "operatorLabel": "Gassco",
            "periodType": "day",
            "from": five_days_ago,
            "to": yesterday,
            "limit": 10
        }
    )
    
    # Test 7: Aggregated data (alternative endpoint)
    results['aggregated'] = test_endpoint(
        "Aggregated Data - Norway",
        f"{BASE_URL}/aggregatedData.json",
        {
            "countryKey": "NO",
            "from": five_days_ago,
            "to": yesterday,
            "limit": 10
        }
    )
    
    # Summary
    print(f"\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")
    for name, success in results.items():
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"{name}: {status}")
    
    passed = sum(1 for s in results.values() if s)
    print(f"\nTotal: {passed}/{len(results)} endpoints working")
    
    if passed == 0:
        print("\n⚠️  All endpoints failed - ENTSOG API may be down or blocked")
        print("Try accessing https://transparency.entsog.eu/ in a browser to verify")

if __name__ == "__main__":
    main()
