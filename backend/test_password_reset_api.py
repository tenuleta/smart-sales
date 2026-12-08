#!/usr/bin/env python
"""
Test script for password reset API endpoints
"""
import os
import sys
import django
import requests
import json

# Add the backend directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from django.contrib.auth.models import User

def test_password_reset_request():
    """Test password reset request API"""
    print("🔧 Testing Password Reset Request API")
    print("=" * 50)
    
    # Create a test user if it doesn't exist
    test_email = "test@example.com"
    test_username = "testuser"
    
    try:
        user = User.objects.get(username=test_username)
        print(f"✅ Found existing test user: {user.username}")
    except User.DoesNotExist:
        user = User.objects.create_user(
            username=test_username,
            email=test_email,
            first_name="Test",
            last_name="User"
        )
        print(f"✅ Created test user: {user.username}")
    
    # Test the API endpoint
    url = "http://localhost:8000/api/auth/request-password-reset/"
    data = {"email": test_email}
    
    try:
        response = requests.post(url, json=data)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.json()}")
        
        if response.status_code == 200:
            print("✅ Password reset request API is working!")
            return True
        else:
            print("❌ Password reset request API failed")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to Django server. Make sure it's running on port 8000.")
        return False
    except Exception as e:
        print(f"❌ Error testing API: {str(e)}")
        return False

def main():
    """Main test function"""
    print("🚀 Smart Sales Password Reset API Test")
    print("=" * 60)
    
    success = test_password_reset_request()
    
    if success:
        print("\n🎉 Password reset API test passed!")
        print("\n📧 Check the Django server console for the email output!")
    else:
        print("\n❌ Password reset API test failed.")
        print("\n💡 Make sure the Django server is running: python manage.py runserver 8000")
    
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
