#!/usr/bin/env python
import requests
import json

def test_login():
    url = "http://127.0.0.1:8000/api/auth/login/"
    
    # Test with admin user
    test_credentials = [
        {"username": "admin", "password": "admin123"},
        {"username": "bacha", "password": "password123"},  # Try common password
        {"username": "tenu", "password": "password123"},   # Try common password
    ]
    
    for creds in test_credentials:
        print(f"\n=== Testing login with {creds['username']} ===")
        
        try:
            response = requests.post(url, json=creds, timeout=10)
            print(f"Status Code: {response.status_code}")
            print(f"Response: {response.text}")
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    print("✅ Login successful!")
                    print(f"User: {data.get('user', {}).get('username')}")
                    break
                else:
                    print("❌ Login failed:", data.get('error'))
            else:
                print("❌ HTTP Error:", response.status_code)
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Request failed: {e}")
    
    # Test server connectivity
    print(f"\n=== Testing server connectivity ===")
    try:
        response = requests.get("http://127.0.0.1:8000/api/", timeout=5)
        print(f"Server status: {response.status_code}")
    except requests.exceptions.RequestException as e:
        print(f"❌ Server not reachable: {e}")

if __name__ == "__main__":
    test_login()
