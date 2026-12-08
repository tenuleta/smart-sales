#!/usr/bin/env python
"""
Test password reset email with correct frontend URL (localhost:3002)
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
from sales.email_utils import send_password_reset_email
from sales.models import PasswordResetToken
import secrets

def test_password_reset_with_correct_url():
    """Test password reset email with localhost:3002 URL"""
    print("🔐 Testing Password Reset Email with Correct Frontend URL")
    print("=" * 60)
    
    test_email = "bachacode5@gmail.com"
    
    try:
        # Get existing user
        user = User.objects.filter(email=test_email).first()
        if not user:
            print(f"❌ No user found with email: {test_email}")
            return False
        
        print(f"✅ Found user: {user.username} ({user.email})")
        
        # Check current frontend URL configuration
        frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:3000')
        print(f"🌐 Frontend URL: {frontend_url}")
        
        if 'localhost:3002' not in frontend_url:
            print("❌ Frontend URL is not set to localhost:3002!")
            print("💡 Please check the .env file configuration.")
            return False
        
        print("✅ Frontend URL is correctly set to localhost:3002")
        
        # Generate reset token
        reset_token = secrets.token_urlsafe(32)
        reset_url = f"{frontend_url}/reset-password/{reset_token}"
        
        # Clean up old tokens
        PasswordResetToken.objects.filter(user=user).delete()
        
        # Create new password reset token
        PasswordResetToken.objects.create(
            user=user,
            token=reset_token
        )
        
        print(f"\n📤 Sending password reset email...")
        print(f"📧 To: {test_email}")
        print(f"🔗 Reset URL: {reset_url}")
        
        # Send password reset email
        result = send_password_reset_email(
            user=user,
            reset_token=reset_token,
            reset_url=reset_url
        )
        
        if result:
            print("\n✅ Password reset email sent successfully!")
            print("📧 Check your email inbox for the password reset email")
            print("🔗 The reset link should now point to localhost:3002")
            print("\n💡 Email should contain:")
            print(f"   - Reset link: {reset_url}")
            print(f"   - Correct port: 3002 (not 3000)")
            return True
        else:
            print("❌ Failed to send password reset email")
            return False
            
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_via_api():
    """Test password reset via the API endpoint"""
    print("\n🌐 Testing Password Reset via API Endpoint")
    print("=" * 50)
    
    import urllib.request
    import json
    
    test_email = "bachacode5@gmail.com"
    url = "http://127.0.0.1:8000/api/auth/request-password-reset/"
    data = {"email": test_email}
    
    json_data = json.dumps(data).encode('utf-8')
    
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
        print(f"📤 Making API request to: {url}")
        print(f"📝 Email: {test_email}")
        
        with urllib.request.urlopen(req) as response:
            response_data = response.read().decode('utf-8')
            status_code = response.getcode()
            
            print(f"✅ Status Code: {status_code}")
            print(f"📄 Response: {response_data}")
            
            if status_code == 200:
                print("🎉 API password reset request successful!")
                print("📧 Check email inbox - reset link should use localhost:3002")
                return True
            else:
                print("❌ API request failed")
                return False
                
    except Exception as e:
        print(f"❌ API request error: {str(e)}")
        return False

def main():
    """Main test function"""
    print("🚀 Password Reset URL Configuration Test")
    print("=" * 70)
    
    # Test direct email sending
    direct_test = test_password_reset_with_correct_url()
    
    # Test via API
    api_test = test_via_api()
    
    print("\n" + "=" * 70)
    print("📊 TEST RESULTS")
    print("=" * 70)
    print(f"Direct Email Test: {'✅ PASS' if direct_test else '❌ FAIL'}")
    print(f"API Endpoint Test: {'✅ PASS' if api_test else '❌ FAIL'}")
    
    if direct_test and api_test:
        print("\n🎉 ALL TESTS PASSED!")
        print("🔗 Password reset emails now use localhost:3002")
        print("💡 Try the forgot password feature in your frontend!")
    else:
        print("\n❌ SOME TESTS FAILED!")
        print("🔍 Please check the error messages above.")
    
    return direct_test and api_test

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
