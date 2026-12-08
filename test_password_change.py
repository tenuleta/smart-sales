#!/usr/bin/env python3
"""
Test script for password change functionality
"""
import requests
import json

# Configuration
BASE_URL = "http://localhost:8000"
LOGIN_URL = f"{BASE_URL}/api/auth/login/"
CHANGE_PASSWORD_URL = f"{BASE_URL}/api/auth/change-password/"

def test_password_change():
    """Test the password change functionality"""
    
    # Test credentials (you'll need to create a test user first)
    test_user = {
        "username": "testuser",
        "password": "testpass123"
    }
    
    print("Testing Password Change Functionality")
    print("=" * 50)
    
    # Step 1: Login to get access token
    print("1. Logging in...")
    login_response = requests.post(LOGIN_URL, json=test_user)
    
    if login_response.status_code != 200:
        print(f"❌ Login failed: {login_response.status_code}")
        print(f"Response: {login_response.text}")
        return
    
    login_data = login_response.json()
    access_token = login_data.get('access')
    
    if not access_token:
        print("❌ No access token received")
        return
    
    print("✅ Login successful")
    
    # Step 2: Test password change
    print("\n2. Testing password change...")
    
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }
    
    password_change_data = {
        "current_password": "testpass123",
        "new_password": "newtestpass123",
        "confirm_password": "newtestpass123"
    }
    
    change_response = requests.post(CHANGE_PASSWORD_URL, 
                                  json=password_change_data, 
                                  headers=headers)
    
    print(f"Status Code: {change_response.status_code}")
    print(f"Response: {json.dumps(change_response.json(), indent=2)}")
    
    if change_response.status_code == 200:
        print("✅ Password change successful")
        
        # Step 3: Test login with new password
        print("\n3. Testing login with new password...")
        new_login_data = {
            "username": "testuser",
            "password": "newtestpass123"
        }
        
        new_login_response = requests.post(LOGIN_URL, json=new_login_data)
        
        if new_login_response.status_code == 200:
            print("✅ Login with new password successful")
            
            # Step 4: Change password back
            print("\n4. Changing password back...")
            new_headers = {
                "Authorization": f"Bearer {new_login_response.json().get('access')}",
                "Content-Type": "application/json"
            }
            
            revert_password_data = {
                "current_password": "newtestpass123",
                "new_password": "testpass123",
                "confirm_password": "testpass123"
            }
            
            revert_response = requests.post(CHANGE_PASSWORD_URL, 
                                          json=revert_password_data, 
                                          headers=new_headers)
            
            if revert_response.status_code == 200:
                print("✅ Password reverted successfully")
            else:
                print(f"❌ Failed to revert password: {revert_response.status_code}")
                print(f"Response: {revert_response.text}")
        else:
            print(f"❌ Login with new password failed: {new_login_response.status_code}")
            print(f"Response: {new_login_response.text}")
    else:
        print(f"❌ Password change failed: {change_response.status_code}")

if __name__ == "__main__":
    test_password_change()
