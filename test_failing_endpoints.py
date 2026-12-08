import requests
import json

# Test the failing endpoints
BASE_URL = "http://127.0.0.1:8000"

def get_auth_token():
    """Get authentication token"""
    login_data = {
        'username': 'bacha',
        'password': 'bacha123'
    }
    
    try:
        response = requests.post(f"{BASE_URL}/api/auth/login/", json=login_data)
        if response.status_code == 200:
            return response.json().get('access')
        else:
            print(f"Login failed: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"Login error: {e}")
        return None

def test_endpoint(endpoint, token, description):
    """Test a specific endpoint"""
    headers = {'Authorization': f'Bearer {token}'}
    
    print(f"\n{'='*50}")
    print(f"Testing: {description}")
    print(f"Endpoint: {endpoint}")
    print(f"{'='*50}")
    
    try:
        response = requests.get(f"{BASE_URL}{endpoint}", headers=headers)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ SUCCESS")
            print(f"Response keys: {list(data.keys()) if isinstance(data, dict) else 'Not a dict'}")
            if isinstance(data, dict):
                for key, value in data.items():
                    if isinstance(value, list):
                        print(f"  {key}: {len(value)} items")
                    else:
                        print(f"  {key}: {value}")
        else:
            print(f"❌ FAILED")
            print(f"Response: {response.text[:500]}")
            
    except Exception as e:
        print(f"❌ ERROR: {e}")

def main():
    print("Testing failing endpoints...")
    
    # Get authentication token
    token = get_auth_token()
    if not token:
        print("Failed to get authentication token")
        return
    
    print(f"✅ Got authentication token")
    
    # Test endpoints that are failing
    endpoints_to_test = [
        ("/api/sales/low_stock_alerts/", "Low Stock Alerts"),
        ("/api/out-of-stock/", "Out of Stock Products"),
        ("/api/reports/financial/?type=profit_loss", "Financial Report - P&L"),
        ("/api/products/performance/?period=last_30_days", "Product Performance"),
        ("/api/products/recommendations/?period=last_30_days", "Product Recommendations"),
    ]
    
    for endpoint, description in endpoints_to_test:
        test_endpoint(endpoint, token, description)
    
    print(f"\n{'='*50}")
    print("Testing completed!")
    print(f"{'='*50}")

if __name__ == "__main__":
    main()
