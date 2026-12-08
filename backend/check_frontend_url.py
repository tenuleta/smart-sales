#!/usr/bin/env python
"""
Check the current frontend URL configuration in Django settings
"""
import os
import sys
import django

# Add the backend directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from django.conf import settings

def check_frontend_url():
    """Check the current frontend URL configuration"""
    print("🔧 Checking Frontend URL Configuration")
    print("=" * 50)
    
    # Check .env file directly
    env_file = '.env'
    if os.path.exists(env_file):
        print("📄 .env file contents:")
        with open(env_file, 'r') as f:
            for line in f:
                if 'FRONTEND_URL' in line or 'SITE_URL' in line:
                    print(f"   {line.strip()}")
    
    print("\n🔧 Django Settings:")
    frontend_url = getattr(settings, 'FRONTEND_URL', 'Not set')
    site_url = getattr(settings, 'SITE_URL', 'Not set')
    
    print(f"   FRONTEND_URL: {frontend_url}")
    print(f"   SITE_URL: {site_url}")
    
    # Check if using correct port
    if 'localhost:3002' in frontend_url:
        print("✅ Frontend URL is correctly set to localhost:3002")
        return True
    else:
        print("❌ Frontend URL is NOT set to localhost:3002")
        print("💡 Expected: http://localhost:3002")
        print(f"💡 Actual: {frontend_url}")
        return False

if __name__ == "__main__":
    check_frontend_url()
