#!/usr/bin/env python
"""
Check for and clean up duplicate users in the database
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
from django.db.models import Count

def check_duplicate_users():
    """Check for users with duplicate email addresses"""
    print("🔍 Checking for Duplicate Users")
    print("=" * 40)
    
    # Find emails that appear more than once
    duplicate_emails = User.objects.values('email').annotate(
        count=Count('email')
    ).filter(count__gt=1)
    
    if not duplicate_emails:
        print("✅ No duplicate email addresses found!")
        return True
    
    print(f"❌ Found {len(duplicate_emails)} email addresses with duplicates:")
    
    for email_data in duplicate_emails:
        email = email_data['email']
        count = email_data['count']
        
        print(f"\n📧 Email: {email} (appears {count} times)")
        
        # Get all users with this email
        users = User.objects.filter(email=email).order_by('date_joined')
        
        for i, user in enumerate(users):
            status = "✅ KEEP" if i == 0 else "❌ DUPLICATE"
            print(f"   {status} - ID: {user.id}, Username: {user.username}, "
                  f"Joined: {user.date_joined}, Active: {user.is_active}")
    
    return False

def clean_duplicate_users():
    """Clean up duplicate users (keep the oldest one)"""
    print("\n🧹 Cleaning Up Duplicate Users")
    print("=" * 40)
    
    # Find emails that appear more than once
    duplicate_emails = User.objects.values('email').annotate(
        count=Count('email')
    ).filter(count__gt=1)
    
    if not duplicate_emails:
        print("✅ No duplicates to clean up!")
        return True
    
    cleaned_count = 0
    
    for email_data in duplicate_emails:
        email = email_data['email']
        
        # Get all users with this email, ordered by date_joined (oldest first)
        users = User.objects.filter(email=email).order_by('date_joined')
        
        # Keep the first (oldest) user, delete the rest
        users_to_delete = users[1:]  # All except the first one
        
        print(f"\n📧 Processing email: {email}")
        print(f"   Keeping user: {users[0].username} (ID: {users[0].id})")
        
        for user in users_to_delete:
            print(f"   Deleting user: {user.username} (ID: {user.id})")
            user.delete()
            cleaned_count += 1
    
    print(f"\n✅ Cleaned up {cleaned_count} duplicate users!")
    return True

def main():
    """Main function"""
    print("🚀 Smart Sales Duplicate User Checker")
    print("=" * 50)
    
    # Check for duplicates
    no_duplicates = check_duplicate_users()
    
    if no_duplicates:
        print("\n🎉 Database is clean! No duplicate users found.")
        return True
    
    # Ask user if they want to clean up
    print("\n⚠️  Duplicate users found!")
    print("💡 This can cause the password reset to fail.")
    
    response = input("\nDo you want to clean up duplicates? (y/N): ").strip().lower()
    
    if response in ['y', 'yes']:
        clean_duplicate_users()
        print("\n🎉 Cleanup complete! Password reset should work now.")
        return True
    else:
        print("\n⚠️  Duplicates not cleaned. Password reset may still fail.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
