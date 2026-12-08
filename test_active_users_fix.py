#!/usr/bin/env python3
"""
Test script to verify the Active Users Dashboard fix
Run this script to test the login functionality and active users data
"""

import requests
import json
from datetime import datetime

# Configuration
BASE_URL = "http://localhost:8000"
TEST_USER = {
    "username": "testuser",
    "password": "testpassword123"
}

def test_login_and_active_users():
    """Test the login process and active users data retrieval"""
    
    print("=== Testing Active Users Dashboard Fix ===\n")
    
    # Step 1: Test login
    print("1. Testing login...")
    login_url = f"{BASE_URL}/api/auth/login/"
    login_data = {
        "username": TEST_USER["username"],
        "password": TEST_USER["password"]
    }
    
    try:
        login_response = requests.post(login_url, json=login_data)
        print(f"Login response status: {login_response.status_code}")
        
        if login_response.status_code == 200:
            login_result = login_response.json()
            access_token = login_result.get('access')
            print("✅ Login successful!")
            print(f"User: {login_result['user']['username']}")
            print(f"Role: {login_result['user'].get('role', {}).get('name', 'No role')}")
        else:
            print("❌ Login failed!")
            print(f"Error: {login_response.text}")
            return
            
    except Exception as e:
        print(f"❌ Login request failed: {e}")
        return
    
    # Step 2: Test debug login info
    print("\n2. Testing debug login info...")
    headers = {"Authorization": f"Bearer {access_token}"}
    debug_url = f"{BASE_URL}/api/auth/debug-login-info/"
    
    try:
        debug_response = requests.get(debug_url, headers=headers)
        print(f"Debug response status: {debug_response.status_code}")
        
        if debug_response.status_code == 200:
            debug_result = debug_response.json()
            print("✅ Debug info retrieved!")
            print(f"Last login: {debug_result['user_info']['last_login']}")
            print(f"Date joined: {debug_result['user_info']['date_joined']}")
            print(f"Current time: {debug_result['timezone_info']['current_time']}")
        else:
            print("❌ Debug info failed!")
            print(f"Error: {debug_response.text}")
            
    except Exception as e:
        print(f"❌ Debug request failed: {e}")
    
    # Step 3: Test manual last_login update
    print("\n3. Testing manual last_login update...")
    update_url = f"{BASE_URL}/api/auth/test-update-last-login/"
    
    try:
        update_response = requests.post(update_url, headers=headers)
        print(f"Update response status: {update_response.status_code}")
        
        if update_response.status_code == 200:
            update_result = update_response.json()
            print("✅ Last login updated!")
            print(f"New last login: {update_result['last_login']}")
        else:
            print("❌ Update failed!")
            print(f"Error: {update_response.text}")
            
    except Exception as e:
        print(f"❌ Update request failed: {e}")
    
    # Step 4: Test active users data (requires admin/manager role)
    print("\n4. Testing active users data...")
    active_users_url = f"{BASE_URL}/api/active-users/"
    
    try:
        active_response = requests.get(active_users_url, headers=headers)
        print(f"Active users response status: {active_response.status_code}")
        
        if active_response.status_code == 200:
            active_result = active_response.json()
            print("✅ Active users data retrieved!")
            print(f"Total users: {active_result['total_users']}")
            print(f"Active last 30 days: {active_result['active_last_30_days']}")
            print(f"Active last 7 days: {active_result['active_last_7_days']}")
            print(f"Active last 24 hours: {active_result['active_last_24_hours']}")
            print(f"Activity percentage: {active_result['activity_percentage']}%")
            
            # Show debug info if available
            if 'debug_info' in active_result:
                debug_info = active_result['debug_info']
                print(f"\nDebug Info:")
                print(f"Query time: {debug_info['query_time']}")
                print(f"Timezone: {debug_info['timezone']}")
                print(f"Users with null login: {debug_info['users_with_null_login']}")
                
        elif active_response.status_code == 403:
            print("⚠️  Access denied - user needs admin/manager role for active users data")
        else:
            print("❌ Active users data failed!")
            print(f"Error: {active_response.text}")
            
    except Exception as e:
        print(f"❌ Active users request failed: {e}")
    
    print("\n=== Test Complete ===")

def print_usage():
    """Print usage instructions"""
    print("=== Active Users Dashboard Fix Test ===")
    print()
    print("This script tests the login functionality and active users dashboard.")
    print()
    print("Prerequisites:")
    print("1. Django server running on http://localhost:8000")
    print("2. Test user created with credentials:")
    print(f"   Username: {TEST_USER['username']}")
    print(f"   Password: {TEST_USER['password']}")
    print()
    print("To create a test user, run:")
    print("python manage.py shell")
    print(">>> from django.contrib.auth.models import User")
    print(f">>> User.objects.create_user('{TEST_USER['username']}', 'test@example.com', '{TEST_USER['password']}')")
    print()
    print("Or use the management command:")
    print("python manage.py debug_user_logins --update-recent-logins")
    print()

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] in ['--help', '-h']:
        print_usage()
    else:
        test_login_and_active_users()
