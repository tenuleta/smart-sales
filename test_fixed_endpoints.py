#!/usr/bin/env python
"""
Test the fixed endpoints
"""
import urllib.request
import urllib.parse
import json

BASE_URL = "http://127.0.0.1:8000"

def get_auth_token():
    """Get authentication token"""
    login_data = {
        'username': 'bacha',
        'password': 'bacha123'
    }
    
    try:
        data = json.dumps(login_data).encode('utf-8')
        req = urllib.request.Request(f"{BASE_URL}/api/auth/login/", data=data)
        req.add_header('Content-Type', 'application/json')
        
        with urllib.request.urlopen(req) as response:
            if response.status == 200:
                result = json.loads(response.read().decode())
                return result.get('access')
            else:
                print(f"Login failed: {response.status}")
                return None
    except Exception as e:
        print(f"Login error: {e}")
        return None

def test_endpoint(endpoint, description, token):
    """Test a specific endpoint"""
    print(f"\n{'='*50}")
    print(f"Testing: {description}")
    print(f"Endpoint: {endpoint}")
    print(f"{'='*50}")
    
    try:
        req = urllib.request.Request(f"{BASE_URL}{endpoint}")
        req.add_header('Authorization', f'Bearer {token}')
        req.add_header('Content-Type', 'application/json')
        
        with urllib.request.urlopen(req) as response:
            status = response.status
            data = response.read().decode()
            
            print(f"Status Code: {status}")
            
            if status == 200:
                print(f"✅ SUCCESS")
                try:
                    json_data = json.loads(data)
                    if isinstance(json_data, dict):
                        print(f"Response keys: {list(json_data.keys())}")
                        for key, value in json_data.items():
                            if isinstance(value, list):
                                print(f"  {key}: {len(value)} items")
                            else:
                                print(f"  {key}: {str(value)[:50]}")
                except json.JSONDecodeError:
                    print(f"Response (first 100 chars): {data[:100]}")
            else:
                print(f"❌ FAILED")
                print(f"Response: {data[:300]}")
                
    except urllib.error.HTTPError as e:
        print(f"❌ HTTP ERROR: {e.code}")
        print(f"Response: {e.read().decode()[:300]}")
    except Exception as e:
        print(f"❌ ERROR: {e}")

def main():
    print("Testing the fixed endpoints...")
    
    # Get authentication token
    token = get_auth_token()
    if not token:
        print("Failed to get authentication token")
        return
    
    print(f"✅ Got authentication token")
    
    # Test the previously failing endpoints
    endpoints_to_test = [
        ("/api/products/low-stock-alerts/", "Low Stock Alerts (Fixed)"),
        ("/api/out-of-stock/", "Out of Stock Products (Fixed)"),
        ("/api/products/performance/?period=last_30_days", "Product Performance (Fixed)"),
    ]
    
    for endpoint, description in endpoints_to_test:
        test_endpoint(endpoint, description, token)
    
    print(f"\n{'='*50}")
    print("Testing completed!")
    print(f"{'='*50}")

if __name__ == "__main__":
    main()
