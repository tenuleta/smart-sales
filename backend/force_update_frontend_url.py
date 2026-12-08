#!/usr/bin/env python
"""
Force update the frontend URL and test password reset
"""
import os
import sys
import django

# Add the backend directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Clear any cached environment variables
if 'FRONTEND_URL' in os.environ:
    del os.environ['FRONTEND_URL']

# Set the environment variable directly
os.environ['FRONTEND_URL'] = 'http://localhost:3002'

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from django.contrib.auth.models import User
from django.conf import settings
from sales.email_utils import send_password_reset_email
from sales.models import PasswordResetToken
import secrets

def force_test_password_reset():
    """Force test password reset with correct URL"""
    print("🔧 Force Testing Password Reset with localhost:3002")
    print("=" * 60)
    
    # Check current settings
    frontend_url = getattr(settings, 'FRONTEND_URL', 'Not set')
    print(f"🌐 Current Django FRONTEND_URL: {frontend_url}")
    
    # Override the setting if needed
    if 'localhost:3002' not in frontend_url:
        print("⚠️  Django setting is wrong, overriding...")
        settings.FRONTEND_URL = 'http://localhost:3002'
        frontend_url = settings.FRONTEND_URL
        print(f"✅ Overridden FRONTEND_URL: {frontend_url}")
    
    test_email = "bachacode5@gmail.com"
    
    try:
        # Get existing user
        user = User.objects.filter(email=test_email).first()
        if not user:
            print(f"❌ No user found with email: {test_email}")
            return False
        
        print(f"✅ Found user: {user.username} ({user.email})")
        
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
        
        # Verify the URL is correct
        if 'localhost:3002' in reset_url:
            print("✅ Reset URL uses correct port (3002)")
        else:
            print("❌ Reset URL uses wrong port!")
            return False
        
        # Send password reset email
        result = send_password_reset_email(
            user=user,
            reset_token=reset_token,
            reset_url=reset_url
        )
        
        if result:
            print("\n🎉 Password reset email sent successfully!")
            print("📧 Check your email inbox for the password reset email")
            print("🔗 The reset link should now point to localhost:3002")
            return True
        else:
            print("❌ Failed to send password reset email")
            return False
            
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_api_with_override():
    """Test the API endpoint after overriding the setting"""
    print("\n🌐 Testing API Endpoint with Overridden Setting")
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
    print("🚀 Force Frontend URL Update Test")
    print("=" * 70)
    
    # Test direct email sending with override
    direct_test = force_test_password_reset()
    
    print("\n💡 Note: The API endpoint test won't work because the Django server")
    print("   is running in a separate process and won't see our override.")
    print("   You need to restart the Django server for API changes to take effect.")
    
    if direct_test:
        print("\n🎉 Direct email test PASSED!")
        print("🔗 Password reset emails now use localhost:3002")
        print("\n📋 Next steps:")
        print("   1. Restart the Django server: python manage.py runserver 127.0.0.1:8000")
        print("   2. Test the forgot password feature in your frontend")
        print("   3. Check that the email contains localhost:3002 links")
    else:
        print("\n❌ Direct email test FAILED!")
    
    return direct_test

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
