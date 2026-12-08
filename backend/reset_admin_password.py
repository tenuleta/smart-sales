#!/usr/bin/env python
import os
import sys
import django

# Add the backend directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from django.contrib.auth.models import User

def reset_admin_password():
    try:
        # Find admin user
        admin_user = User.objects.get(username='admin')
        
        # Reset password
        admin_user.set_password('admin123')
        admin_user.save()
        
        print("✅ Admin password reset successfully!")
        print("Username: admin")
        print("Password: admin123")
        
    except User.DoesNotExist:
        print("❌ Admin user not found")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    reset_admin_password()
