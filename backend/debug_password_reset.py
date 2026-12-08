#!/usr/bin/env python
"""
Debug script for password reset functionality
"""
import os
import sys
import django

# Add the backend directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from django.contrib.auth.models import User
from django.conf import settings
from sales.models import PasswordResetToken
from sales.auth_views import request_password_reset
from django.test import RequestFactory
import json

def debug_password_reset():
    """Debug the password reset functionality"""
    print("🔍 Debugging Password Reset Functionality")
    print("=" * 50)
    
    # Check if user exists
    test_email = "test@example.com"
    test_username = "testuser"
    
    try:
        user = User.objects.get(username=test_username)
        print(f"✅ Found test user: {user.username} ({user.email})")
    except User.DoesNotExist:
        user = User.objects.create_user(
            username=test_username,
            email=test_email,
            first_name="Test",
            last_name="User"
        )
        print(f"✅ Created test user: {user.username} ({user.email})")
    
    # Test the request_password_reset function directly
    print("\n🧪 Testing request_password_reset function directly...")
    
    # Create a mock request
    factory = RequestFactory()
    request_data = {'email': test_email}
    request = factory.post('/api/auth/request-password-reset/', 
                          data=json.dumps(request_data),
                          content_type='application/json')
    request.data = request_data
    
    try:
        response = request_password_reset(request)
        print(f"Status Code: {response.status_code}")
        print(f"Response Data: {response.data}")
        
        if response.status_code == 200:
            print("✅ Password reset function works!")
            
            # Check if token was created
            tokens = PasswordResetToken.objects.filter(user=user)
            print(f"📝 Password reset tokens created: {tokens.count()}")
            
            if tokens.exists():
                latest_token = tokens.latest('created_at')
                print(f"   Latest token: {latest_token.token[:20]}...")
                print(f"   Expires at: {latest_token.expires_at}")
                print(f"   Is valid: {latest_token.is_valid()}")
            
            return True
        else:
            print("❌ Password reset function failed")
            return False
            
    except Exception as e:
        print(f"❌ Error testing password reset function: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def check_configuration():
    """Check Django configuration"""
    print("\n⚙️ Checking Django Configuration")
    print("=" * 40)
    
    print(f"Django Settings Module: {os.environ.get('DJANGO_SETTINGS_MODULE')}")
    print(f"Debug Mode: {settings.DEBUG}")
    print(f"Database Engine: {settings.DATABASES['default']['ENGINE']}")
    print(f"Email Backend: {settings.EMAIL_BACKEND}")
    print(f"Frontend URL: {getattr(settings, 'FRONTEND_URL', 'Not set')}")
    
    # Check if PasswordResetToken model is accessible
    try:
        count = PasswordResetToken.objects.count()
        print(f"✅ PasswordResetToken model accessible. Current count: {count}")
    except Exception as e:
        print(f"❌ Error accessing PasswordResetToken model: {str(e)}")

def main():
    """Main debug function"""
    print("🚀 Smart Sales Password Reset Debug")
    print("=" * 60)
    
    check_configuration()
    success = debug_password_reset()
    
    if success:
        print("\n🎉 Password reset functionality is working!")
        print("\n💡 If you're still getting errors in the frontend:")
        print("   1. Make sure Django server is running on 127.0.0.1:8000")
        print("   2. Check browser console for CORS errors")
        print("   3. Verify the frontend is making requests to the correct URL")
    else:
        print("\n❌ Password reset functionality has issues.")
    
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
