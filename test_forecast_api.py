#!/usr/bin/env python3
"""
Test script for the Forecast Dashboard API endpoint
"""
import requests
import json
from datetime import datetime, timedelta

# API Configuration
BASE_URL = "http://127.0.0.1:8000"
API_URL = f"{BASE_URL}/api"

def test_forecast_dashboard_api():
    """Test the forecast dashboard API endpoint"""
    
    # First, let's get a list of products to test with
    try:
        print("1. Testing products endpoint...")
        products_response = requests.get(f"{API_URL}/products/")
        
        if products_response.status_code == 200:
            products_data = products_response.json()
            products = products_data.get('results', products_data) if isinstance(products_data, dict) else products_data
            print(f"   ✓ Found {len(products)} products")
            
            if products:
                # Test with the first product
                test_product_id = products[0]['id']
                product_name = products[0]['name']
                print(f"   ✓ Testing with product: {product_name} (ID: {test_product_id})")
                
                # Test the forecast dashboard endpoint
                print(f"\n2. Testing forecast dashboard endpoint...")
                dashboard_url = f"{API_URL}/forecasts/dashboard/{test_product_id}/"
                dashboard_response = requests.get(dashboard_url)
                
                print(f"   Request URL: {dashboard_url}")
                print(f"   Response Status: {dashboard_response.status_code}")
                
                if dashboard_response.status_code == 200:
                    dashboard_data = dashboard_response.json()
                    print("   ✓ Dashboard API working successfully!")
                    print(f"   ✓ Product: {dashboard_data.get('product', {}).get('name', 'N/A')}")
                    print(f"   ✓ Current Stock: {dashboard_data.get('product', {}).get('current_stock', 'N/A')}")
                    print(f"   ✓ Forecast Data Points: {len(dashboard_data.get('forecast_data', []))}")
                    print(f"   ✓ Best Case: {dashboard_data.get('summary', {}).get('best_case', 'N/A')}")
                    print(f"   ✓ Average Case: {dashboard_data.get('summary', {}).get('average_case', 'N/A')}")
                    print(f"   ✓ Worst Case: {dashboard_data.get('summary', {}).get('worst_case', 'N/A')}")
                    print(f"   ✓ Confidence Level: {dashboard_data.get('summary', {}).get('confidence_level', 'N/A')}")
                    print(f"   ✓ Reorder Alert: {dashboard_data.get('reorder_alert', {}).get('show_alert', 'N/A')}")
                    
                    if dashboard_data.get('forecast_data'):
                        print("\n   Sample forecast data:")
                        for i, forecast in enumerate(dashboard_data['forecast_data'][:3]):
                            print(f"     - {forecast.get('date')}: {forecast.get('predicted_quantity')} units")
                    
                    return True
                else:
                    print(f"   ✗ Dashboard API failed with status {dashboard_response.status_code}")
                    print(f"   Response: {dashboard_response.text}")
                    return False
            else:
                print("   ✗ No products found to test with")
                return False
        else:
            print(f"   ✗ Products API failed with status {products_response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("   ✗ Could not connect to the API. Make sure Django server is running on http://127.0.0.1:8000")
        return False
    except Exception as e:
        print(f"   ✗ Error: {str(e)}")
        return False

def test_forecasts_endpoint():
    """Test the regular forecasts endpoint"""
    try:
        print("\n3. Testing regular forecasts endpoint...")
        forecasts_response = requests.get(f"{API_URL}/forecasts/")
        
        if forecasts_response.status_code == 200:
            forecasts_data = forecasts_response.json()
            forecasts = forecasts_data.get('results', forecasts_data) if isinstance(forecasts_data, dict) else forecasts_data
            print(f"   ✓ Found {len(forecasts)} forecasts")
            return True
        else:
            print(f"   ✗ Forecasts API failed with status {forecasts_response.status_code}")
            return False
    except Exception as e:
        print(f"   ✗ Error: {str(e)}")
        return False

if __name__ == "__main__":
    print("Testing Forecast Dashboard API")
    print("=" * 50)
    
    success = test_forecast_dashboard_api()
    test_forecasts_endpoint()
    
    print("\n" + "=" * 50)
    if success:
        print("✓ Forecast Dashboard API is working correctly!")
        print("\nYou can now:")
        print("1. Open http://localhost:3000 in your browser")
        print("2. Login to the application")
        print("3. Navigate to Forecast > Dashboard in the sidebar")
        print("4. Select a product to view its forecast dashboard")
    else:
        print("✗ There were issues with the API. Please check the Django server logs.")
