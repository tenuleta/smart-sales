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
from sales.models import UserProfile, Role

def check_and_create_users():
    print("=== User Check ===")
    print(f"Total users: {User.objects.count()}")
    
    # List all users
    for user in User.objects.all():
        print(f"Username: {user.username}, Email: {user.email}, Active: {user.is_active}")
    
    # Check if we have any users, if not create a test user
    if User.objects.count() == 0:
        print("\nNo users found. Creating test user...")
        
        # Check if roles exist
        if Role.objects.count() == 0:
            print("Creating default roles...")
            admin_role = Role.objects.create(name='admin', display_name='Administrator')
            manager_role = Role.objects.create(name='manager', display_name='Manager')
            salesperson_role = Role.objects.create(name='salesperson', display_name='Salesperson')
        else:
            admin_role = Role.objects.filter(name='admin').first()
            if not admin_role:
                admin_role = Role.objects.create(name='admin', display_name='Administrator')
        
        # Create test user
        test_user = User.objects.create_user(
            username='admin',
            email='admin@smartsales.com',
            password='admin123',
            first_name='Admin',
            last_name='User',
            is_active=True
        )
        
        # Create user profile
        UserProfile.objects.create(
            user=test_user,
            role=admin_role
        )
        
        print(f"Created test user: {test_user.username} with password: admin123")
    
    print("\n=== Role Check ===")
    print(f"Total roles: {Role.objects.count()}")
    for role in Role.objects.all():
        print(f"Role: {role.name} ({role.display_name})")

if __name__ == "__main__":
    check_and_create_users()
