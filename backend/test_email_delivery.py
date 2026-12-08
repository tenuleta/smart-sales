#!/usr/bin/env python
"""
Comprehensive email delivery test for Smart Sales application
Tests both welcome emails and password reset emails with actual SMTP delivery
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
from django.core.mail import send_mail
from sales.email_utils import send_welcome_email, send_password_reset_email
from sales.models import Role, UserProfile, PasswordResetToken
import secrets

def test_email_configuration():
    """Test email configuration settings"""
    print("🔧 Testing Email Configuration")
    print("=" * 50)
    
    print(f"Email Backend: {settings.EMAIL_BACKEND}")
    print(f"Email Host: {settings.EMAIL_HOST}")
    print(f"Email Port: {settings.EMAIL_PORT}")
    print(f"Email TLS: {settings.EMAIL_USE_TLS}")
    print(f"Email User: {settings.EMAIL_HOST_USER}")
    print(f"Email Password: {'*' * len(settings.EMAIL_HOST_PASSWORD) if settings.EMAIL_HOST_PASSWORD else 'Not set'}")
    print(f"Default From Email: {settings.DEFAULT_FROM_EMAIL}")
    print(f"Send Welcome Emails: {getattr(settings, 'SEND_WELCOME_EMAILS', 'Not set')}")
    
    # Check if using SMTP backend
    if settings.EMAIL_BACKEND == 'django.core.mail.backends.smtp.EmailBackend':
        print("✅ Using SMTP backend - emails will be sent to real addresses!")
        
        if settings.EMAIL_HOST_USER and settings.EMAIL_HOST_PASSWORD:
            print("✅ SMTP credentials are configured!")
            return True
        else:
            print("❌ SMTP credentials are missing!")
            return False
    else:
        print("⚠️  Using console backend - emails will only appear in console!")
        return False

def test_basic_email_sending():
    """Test basic email sending functionality"""
    print("\n📧 Testing Basic Email Sending")
    print("=" * 40)
    
    test_email = "bachacode5@gmail.com"  # Using the configured email for testing
    
    try:
        send_mail(
            subject='Smart Sales - Email Test',
            message='This is a test email from Smart Sales application to verify SMTP configuration is working correctly.',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[test_email],
            fail_silently=False
        )
        print(f"✅ Basic email sent successfully to {test_email}")
        return True
    except Exception as e:
        print(f"❌ Failed to send basic email: {str(e)}")
        return False

def test_welcome_email():
    """Test welcome email functionality"""
    print("\n👋 Testing Welcome Email")
    print("=" * 40)
    
    # Create a test user for welcome email
    test_username = "test_welcome_user"
    test_email = "bachacode5@gmail.com"
    test_password = "TestPassword123!"
    
    try:
        # Clean up any existing test user
        User.objects.filter(username=test_username).delete()
        
        # Create test user
        user = User.objects.create_user(
            username=test_username,
            email=test_email,
            first_name="Test",
            last_name="User",
            password=test_password
        )
        
        # Get or create a role for the user
        try:
            role = Role.objects.get(name='salesperson')
        except Role.DoesNotExist:
            # Create a basic role if it doesn't exist
            role = Role.objects.create(
                name='salesperson',
                display_name='Salesperson'
            )
        
        # Create user profile
        UserProfile.objects.create(user=user, role=role)
        
        # Get admin user as the creator
        admin_user = User.objects.filter(is_superuser=True).first()
        if not admin_user:
            admin_user = User.objects.create_superuser(
                username='test_admin',
                email='admin@test.com',
                password='admin123'
            )
        
        print(f"📤 Sending welcome email to: {test_email}")
        print(f"👤 Created by: {admin_user.username}")
        print(f"🎭 Role: {role.display_name}")
        
        # Send welcome email
        result = send_welcome_email(
            user=user,
            password=test_password,
            created_by=admin_user,
            role=role
        )
        
        if result:
            print("✅ Welcome email sent successfully!")
            print(f"📧 Check {test_email} for the welcome email")
            return True
        else:
            print("❌ Welcome email failed to send")
            return False
            
    except Exception as e:
        print(f"❌ Error testing welcome email: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_password_reset_email():
    """Test password reset email functionality"""
    print("\n🔐 Testing Password Reset Email")
    print("=" * 40)
    
    test_email = "bachacode5@gmail.com"
    
    try:
        # Get or create a test user (handle duplicates)
        try:
            user = User.objects.filter(email=test_email).first()
            if user:
                print(f"✅ Found existing user: {user.username}")
            else:
                user = User.objects.create_user(
                    username="test_reset_user",
                    email=test_email,
                    first_name="Test",
                    last_name="Reset"
                )
                print(f"✅ Created test user: {user.username}")
        except Exception as e:
            print(f"❌ Error getting/creating user: {str(e)}")
            return False
        
        # Generate reset token
        reset_token = secrets.token_urlsafe(32)
        reset_url = f"{getattr(settings, 'FRONTEND_URL', 'http://localhost:3000')}/reset-password/{reset_token}"
        
        # Create password reset token record
        PasswordResetToken.objects.filter(user=user).delete()  # Clean up old tokens
        PasswordResetToken.objects.create(
            user=user,
            token=reset_token
        )
        
        print(f"📤 Sending password reset email to: {test_email}")
        print(f"🔗 Reset URL: {reset_url}")
        
        # Send password reset email
        result = send_password_reset_email(
            user=user,
            reset_token=reset_token,
            reset_url=reset_url
        )
        
        if result:
            print("✅ Password reset email sent successfully!")
            print(f"📧 Check {test_email} for the password reset email")
            return True
        else:
            print("❌ Password reset email failed to send")
            return False
            
    except Exception as e:
        print(f"❌ Error testing password reset email: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main test function"""
    print("🚀 Smart Sales Email Delivery Test")
    print("=" * 60)
    
    # Test email configuration
    config_ok = test_email_configuration()
    
    if not config_ok:
        print("\n❌ Email configuration issues detected!")
        print("💡 Please check your .env file and Django settings.")
        return False
    
    print("\n" + "=" * 60)
    
    # Test basic email sending
    basic_ok = test_basic_email_sending()
    
    # Test welcome email
    welcome_ok = test_welcome_email()
    
    # Test password reset email
    reset_ok = test_password_reset_email()
    
    print("\n" + "=" * 60)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 60)
    print(f"Email Configuration: {'✅ PASS' if config_ok else '❌ FAIL'}")
    print(f"Basic Email Sending: {'✅ PASS' if basic_ok else '❌ FAIL'}")
    print(f"Welcome Email: {'✅ PASS' if welcome_ok else '❌ FAIL'}")
    print(f"Password Reset Email: {'✅ PASS' if reset_ok else '❌ FAIL'}")
    
    all_passed = config_ok and basic_ok and welcome_ok and reset_ok
    
    if all_passed:
        print("\n🎉 ALL TESTS PASSED!")
        print("📧 Both welcome emails and password reset emails should now work!")
        print("💡 Check the recipient email inbox for the test emails.")
    else:
        print("\n❌ SOME TESTS FAILED!")
        print("🔍 Please check the error messages above and fix the issues.")
    
    return all_passed

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
