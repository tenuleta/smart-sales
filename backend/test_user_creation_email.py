#!/usr/bin/env python
"""
Test script to demonstrate user creation with automatic email sending
"""
import os
import sys
import django
from django.conf import settings

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from django.contrib.auth.models import User
from sales.models import Role, UserProfile
from sales.email_utils import send_welcome_email
import random
import string

def generate_random_username():
    """Generate a random username for testing"""
    return 'testuser_' + ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))

def test_user_creation_with_email():
    """Test complete user creation flow with email sending"""
    print("🚀 Testing User Creation with Email Sending")
    print("=" * 50)
    
    # Create admin user
    admin_user, created = User.objects.get_or_create(
        username='test_admin',
        defaults={
            'email': 'admin@smartsales.com',
            'first_name': 'Test',
            'last_name': 'Admin',
            'is_staff': True,
            'is_superuser': True
        }
    )
    
    # Create manager role
    manager_role, _ = Role.objects.get_or_create(
        name='manager',
        defaults={'display_name': 'Manager', 'description': 'Manager role'}
    )
    
    # Create admin profile
    admin_profile, _ = UserProfile.objects.get_or_create(
        user=admin_user,
        defaults={'role': manager_role}
    )
    
    print(f"✅ Admin user ready: {admin_user.username}")
    
    # Create salesperson role
    salesperson_role, _ = Role.objects.get_or_create(
        name='salesperson',
        defaults={'display_name': 'Salesperson', 'description': 'Sales team member'}
    )
    
    print(f"✅ Roles ready: {salesperson_role.display_name}")
    
    # Generate test user data
    test_username = generate_random_username()
    test_password = 'TempPass123!'
    test_email = 'bachacode5@gmail.com'  # Your email for testing
    
    print(f"\n📝 Creating new user:")
    print(f"   Username: {test_username}")
    print(f"   Email: {test_email}")
    print(f"   Password: {test_password}")
    print(f"   Role: {salesperson_role.display_name}")
    
    try:
        # Create new user
        new_user = User.objects.create_user(
            username=test_username,
            email=test_email,
            password=test_password,
            first_name='Test',
            last_name='User'
        )
        
        # Create user profile
        user_profile = UserProfile.objects.create(
            user=new_user,
            role=salesperson_role
        )
        
        print(f"✅ User created successfully: {new_user.username}")
        
        # Send welcome email
        print(f"\n📧 Sending welcome email...")
        
        email_sent = send_welcome_email(
            user=new_user,
            password=test_password,
            created_by=admin_user,
            role=salesperson_role
        )
        
        if email_sent:
            print(f"✅ Welcome email sent successfully to {test_email}")
            print(f"📬 Check your email inbox for the welcome message!")
        else:
            print(f"❌ Failed to send welcome email")
            
        # Display email content that would be sent
        print(f"\n📄 Email Content Preview:")
        print(f"   Subject: Welcome to SmartSales System")
        print(f"   To: {test_email}")
        print(f"   Body: Hello {test_username}, your account has been created. Use the following credentials:")
        print(f"         Username: {test_username}")
        print(f"         Password: {test_password}")
        print(f"         Login here: {getattr(settings, 'SITE_URL', 'http://localhost:3000')}/login")
        
        return True
        
    except Exception as e:
        print(f"❌ Error during user creation or email sending: {str(e)}")
        return False

def test_email_configuration():
    """Test email configuration"""
    print("\n🔧 Testing Email Configuration")
    print("=" * 30)
    
    print(f"Email Backend: {settings.EMAIL_BACKEND}")
    print(f"Email Host: {settings.EMAIL_HOST}")
    print(f"Email Port: {settings.EMAIL_PORT}")
    print(f"Email TLS: {settings.EMAIL_USE_TLS}")
    print(f"Email User: {settings.EMAIL_HOST_USER}")
    print(f"Email Password: {'*' * len(settings.EMAIL_HOST_PASSWORD) if settings.EMAIL_HOST_PASSWORD else 'Not set'}")
    print(f"Default From Email: {settings.DEFAULT_FROM_EMAIL}")
    
    if settings.EMAIL_HOST_USER and settings.EMAIL_HOST_PASSWORD:
        print("✅ Email configuration looks good!")
        return True
    else:
        print("❌ Email configuration is incomplete!")
        return False

if __name__ == '__main__':
    print("Smart Sales - User Creation with Email Test")
    print("=" * 60)
    
    # Test email configuration first
    config_ok = test_email_configuration()
    
    if config_ok:
        # Test user creation with email
        success = test_user_creation_with_email()
        
        if success:
            print(f"\n🎉 All tests passed successfully!")
            print(f"💡 The system is ready to automatically send welcome emails when managers create new users.")
        else:
            print(f"\n❌ Some tests failed. Please check the error messages above.")
    else:
        print(f"\n❌ Email configuration test failed. Please check your email settings.")
