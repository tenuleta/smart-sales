#!/usr/bin/env python3
"""
Simple test to verify the forecast dashboard API endpoint
"""
import urllib.request
import json

def test_api():
    base_url = "http://127.0.0.1:8000"
    
    print("Testing Forecast Dashboard API...")
    print("=" * 50)
    
    try:
        # Test 1: Get products
        print("1. Testing products endpoint...")
        products_url = f"{base_url}/api/products/"
        
        with urllib.request.urlopen(products_url) as response:
            products_data = json.loads(response.read().decode())
            products = products_data.get('results', products_data) if isinstance(products_data, dict) else products_data
            print(f"   ✓ Found {len(products)} products")
            
            if products:
                first_product = products[0]
                product_id = first_product['id']
                product_name = first_product['name']
                print(f"   ✓ First product: {product_name} (ID: {product_id})")
                
                # Test 2: Test forecast dashboard endpoint
                print(f"\n2. Testing forecast dashboard endpoint...")
                dashboard_url = f"{base_url}/api/forecasts/dashboard/{product_id}/"
                print(f"   URL: {dashboard_url}")
                
                try:
                    with urllib.request.urlopen(dashboard_url) as response:
                        dashboard_data = json.loads(response.read().decode())
                        print("   ✓ Dashboard API working!")
                        print(f"   ✓ Product: {dashboard_data.get('product', {}).get('name', 'N/A')}")
                        print(f"   ✓ Current Stock: {dashboard_data.get('product', {}).get('current_stock', 'N/A')}")
                        print(f"   ✓ Forecast Data Points: {len(dashboard_data.get('forecast_data', []))}")
                        print(f"   ✓ Best Case: {dashboard_data.get('summary', {}).get('best_case', 'N/A')}")
                        print(f"   ✓ Average Case: {dashboard_data.get('summary', {}).get('average_case', 'N/A')}")
                        print(f"   ✓ Worst Case: {dashboard_data.get('summary', {}).get('worst_case', 'N/A')}")
                        print(f"   ✓ Reorder Alert: {dashboard_data.get('reorder_alert', {}).get('show_alert', 'N/A')}")
                        
                        return True
                        
                except urllib.error.HTTPError as e:
                    print(f"   ✗ Dashboard API failed with status {e.code}")
                    print(f"   Error: {e.read().decode()}")
                    return False
            else:
                print("   ✗ No products found")
                return False
                
    except urllib.error.URLError as e:
        print(f"   ✗ Connection error: {e}")
        print("   Make sure Django server is running on http://127.0.0.1:8000")
        return False
    except Exception as e:
        print(f"   ✗ Unexpected error: {e}")
        return False

if __name__ == "__main__":
    success = test_api()
    print("\n" + "=" * 50)
    if success:
        print("✓ API is working correctly!")
        print("\nThe issue might be with:")
        print("1. Frontend authentication")
        print("2. CORS configuration")
        print("3. Frontend API calls")
        print("\nCheck the browser console for more details.")
    else:
        print("✗ API has issues. Check Django server logs.")
