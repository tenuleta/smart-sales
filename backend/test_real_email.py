#!/usr/bin/env python
"""
Test password reset with a real email from the database
"""
import urllib.request
import urllib.parse
import json
import os
import sys
import django

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from django.contrib.auth.models import User

def test_with_real_email():
    """Test password reset with an actual email from the database"""
    print("🧪 Testing Password Reset with Real Email")
    print("=" * 50)
    
    # Get a real user from the database
    users = User.objects.filter(is_active=True)[:3]
    
    if not users:
        print("❌ No active users found in database")
        return False
    
    print("📋 Available users:")
    for user in users:
        print(f"   - {user.username} ({user.email})")
    
    # Test with the first user's email
    test_user = users[0]
    test_email = test_user.email
    
    print(f"\n🎯 Testing with email: {test_email}")
    
    url = "http://127.0.0.1:8000/api/auth/request-password-reset/"
    data = {"email": test_email}
    
    # Convert data to JSON
    json_data = json.dumps(data).encode('utf-8')
    
    # Create request
    req = urllib.request.Request(
        url,
        data=json_data,
        headers={
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        },
        method='POST'
    )
    
    try:
        print(f"📤 Making POST request to: {url}")
        
        with urllib.request.urlopen(req) as response:
            response_data = response.read().decode('utf-8')
            status_code = response.getcode()
            
            print(f"✅ Status Code: {status_code}")
            print(f"📄 Response: {response_data}")
            
            if status_code == 200:
                print("🎉 Password reset with real email is working!")
                print("📧 Check the Django server console for the email output!")
                return True
            else:
                print("❌ Unexpected status code")
                return False
                
    except urllib.error.HTTPError as e:
        print(f"❌ HTTP Error: {e.code}")
        error_response = e.read().decode('utf-8')
        print(f"📄 Error Response: {error_response}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_with_real_email()
    if success:
        print("\n✅ Real email test passed!")
        print("🔥 The forgot password functionality is now working!")
        print("🌐 Try it in the frontend now!")
    else:
        print("\n❌ Real email test failed.")
