#!/usr/bin/env python3
"""Test script to verify all data sources are working correctly"""

import json
import sys
import os
from datetime import datetime
import traceback

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import all data sources
from data_sources.grid_scraper import get_grid_data
from data_sources.gas_data import get_gas_storage_data
from data_sources.n2ex_pricing import get_n2ex_pricing
from data_sources.weather_data import get_weather_data
from data_sources.entsog_data import get_entsog_flow_data

def test_data_source(name, func):
    """Test a data source and print results"""
    print(f"\n{'='*60}")
    print(f"Testing {name}")
    print(f"{'='*60}")
    
    try:
        start_time = datetime.now()
        data = func()
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        # Pretty print the output
        print(f"\nSuccess! Response received in {duration:.2f} seconds")
        print("\nData structure:")
        print(json.dumps(data, indent=2, default=str)[:1000] + "..." if len(json.dumps(data, default=str)) > 1000 else json.dumps(data, indent=2, default=str))
        
        # Print key metrics
        if 'today' in data and data['today']:
            print(f"\nToday's data available: Yes")
            if 'average_price' in data['today']:
                print(f"Average price: {data['today']['average_price']}")
        
        # ENTSOG-specific output
        if 'norwegian_flows' in data:
            flows = data['norwegian_flows']
            print(f"\nNorwegian pipeline flows:")
            print(f"  St Fergus: {flows.get('st_fergus_mcm', 'N/A')} mcm/d")
            print(f"  Easington: {flows.get('easington_mcm', 'N/A')} mcm/d")
            print(f"  Total: {flows.get('total_norwegian_mcm', 'N/A')} mcm/d")
            print(f"  Data date: {data.get('date', 'N/A')}")
            print(f"  Data quality: {data.get('data_quality', 'N/A')}")
        
        return True
        
    except Exception as e:
        print(f"\nERROR: {str(e)}")
        print(f"\nFull traceback:")
        traceback.print_exc()
        return False

def main():
    """Run all data source tests"""
    print("Starting data source tests...")
    print(f"Test time: {datetime.now()}")
    
    # Test each data source
    tests = [
        ("Grid Data (BMRS)", get_grid_data),
        ("Gas Storage Data", get_gas_storage_data),
        ("N2EX Pricing", get_n2ex_pricing),
        ("Weather Data", get_weather_data),
        ("ENTSOG Flow Data (Norwegian pipelines)", get_entsog_flow_data),
    ]
    
    results = {}
    
    for name, func in tests:
        success = test_data_source(name, func)
        results[name] = success
    
    # Summary
    print(f"\n{'='*60}")
    print("TEST SUMMARY")
    print(f"{'='*60}")
    
    for name, success in results.items():
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"{name}: {status}")
    
    total_tests = len(results)
    passed_tests = sum(1 for success in results.values() if success)
    
    print(f"\nTotal: {passed_tests}/{total_tests} tests passed")
    
    # Exit with error code if any tests failed
    sys.exit(0 if passed_tests == total_tests else 1)

if __name__ == "__main__":
    main()
