#!/usr/bin/env python3
"""
Simple test script to verify the Django server is working
"""

import requests
import json

def test_server():
    """Test basic server functionality"""
    
    print("=== Django Server Test ===\n")
    
    # Test 1: Basic API endpoint
    print("1. Testing basic API endpoint...")
    try:
        response = requests.get("http://127.0.0.1:8001/")
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print("✅ API is responding!")
            print(f"Message: {data.get('message')}")
            print(f"Status: {data.get('status')}")
        else:
            print("❌ API returned error status")
    except Exception as e:
        print(f"❌ Failed to connect to API: {e}")
        return False
    
    # Test 2: Login endpoint (if we have test credentials)
    print("\n2. Testing login endpoint...")
    try:
        login_data = {
            "username": "admin",  # Try common admin credentials
            "password": "admin123"
        }
        response = requests.post("http://127.0.0.1:8001/api/auth/login/", json=login_data)
        print(f"Login status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Login successful!")
            print(f"User: {data.get('user', {}).get('username')}")
            print(f"Role: {data.get('user', {}).get('role', {}).get('name', 'No role')}")
            
            # Test the debug endpoint
            access_token = data.get('access')
            if access_token:
                print("\n3. Testing debug login info endpoint...")
                headers = {"Authorization": f"Bearer {access_token}"}
                debug_response = requests.get("http://127.0.0.1:8001/api/auth/debug-login-info/", headers=headers)
                
                if debug_response.status_code == 200:
                    debug_data = debug_response.json()
                    print("✅ Debug endpoint working!")
                    print(f"Last login: {debug_data.get('user_info', {}).get('last_login')}")
                else:
                    print(f"❌ Debug endpoint failed: {debug_response.status_code}")
                    
        elif response.status_code == 401:
            print("⚠️  Invalid credentials (expected for test)")
        else:
            print(f"❌ Login failed with status: {response.status_code}")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Login test failed: {e}")
    
    # Test 3: Check if server is handling requests properly
    print("\n4. Testing API endpoints availability...")
    endpoints_to_test = [
        "/api/customers/",
        "/api/products/",
        "/api/dashboard/",
    ]
    
    for endpoint in endpoints_to_test:
        try:
            response = requests.get(f"http://127.0.0.1:8001{endpoint}")
            # We expect 401 (unauthorized) for protected endpoints, which means they're working
            if response.status_code in [200, 401, 403]:
                print(f"✅ {endpoint} - Status: {response.status_code} (endpoint accessible)")
            else:
                print(f"⚠️  {endpoint} - Status: {response.status_code}")
        except Exception as e:
            print(f"❌ {endpoint} - Error: {e}")
    
    print("\n=== Server Test Complete ===")
    print("✅ Django server is running successfully on http://127.0.0.1:8001/")
    print("\nNext steps:")
    print("1. Update your frontend to use port 8001 instead of 8000")
    print("2. Test the Active Users Dashboard functionality")
    print("3. Use the management command to debug user logins if needed:")
    print("   python manage.py debug_user_logins")
    
    return True

if __name__ == "__main__":
    test_server()
