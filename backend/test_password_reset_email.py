#!/usr/bin/env python
"""
Test script for password reset email functionality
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

def test_email_config():
    """Test email configuration"""
    print("🔧 Testing Email Configuration")
    print("=" * 40)

    print(f"Email Backend: {settings.EMAIL_BACKEND}")
    print(f"Email Host: {settings.EMAIL_HOST}")
    print(f"Email Port: {settings.EMAIL_PORT}")
    print(f"Email TLS: {settings.EMAIL_USE_TLS}")
    print(f"Email User: {settings.EMAIL_HOST_USER}")
    print(f"Email Password: {'*' * len(settings.EMAIL_HOST_PASSWORD) if settings.EMAIL_HOST_PASSWORD else 'Not set'}")
    print(f"Default From Email: {settings.DEFAULT_FROM_EMAIL}")
    print(f"Frontend URL: {settings.FRONTEND_URL}")

    if settings.EMAIL_BACKEND == 'django.core.mail.backends.console.EmailBackend':
        print("✅ Using console email backend for development - emails will appear in console!")
        return True
    elif settings.EMAIL_HOST_USER and settings.EMAIL_HOST_PASSWORD:
        print("✅ Email configuration looks complete!")
        return True
    else:
        print("❌ Email configuration is incomplete!")
        return False

def test_password_reset_email():
    """Test sending password reset email"""
    print("\n📧 Testing Password Reset Email")
    print("=" * 40)
    
    # Check if test user exists, create if not
    test_email = "bachacode5@gmail.com"  # Using the same email as configured
    test_username = "test_reset_user"
    
    try:
        user = User.objects.get(username=test_username)
        print(f"✅ Found existing test user: {user.username}")
    except User.DoesNotExist:
        print(f"Creating test user: {test_username}")
        user = User.objects.create_user(
            username=test_username,
            email=test_email,
            first_name="Test",
            last_name="User"
        )
        print(f"✅ Created test user: {user.username}")
    
    # Test sending password reset email
    reset_token = "test_token_123456"
    reset_url = f"{settings.FRONTEND_URL}/reset-password/{reset_token}"
    
    try:
        print(f"Attempting to send password reset email to: {user.email}")
        print(f"Reset URL: {reset_url}")
        
        result = send_password_reset_email(user, reset_token, reset_url)
        
        if result:
            print("✅ Password reset email sent successfully!")
            return True
        else:
            print("❌ Failed to send password reset email")
            return False
            
    except Exception as e:
        print(f"❌ Error sending password reset email: {str(e)}")
        return False

def main():
    """Main test function"""
    print("🚀 Smart Sales Password Reset Email Test")
    print("=" * 50)
    
    # Test email configuration
    config_ok = test_email_config()
    
    if not config_ok:
        print("\n❌ Email configuration test failed. Please check your .env file.")
        return False
    
    # Test sending password reset email
    email_ok = test_password_reset_email()
    
    if email_ok:
        print("\n🎉 All tests passed! Password reset email functionality is working.")
        return True
    else:
        print("\n❌ Password reset email test failed.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
