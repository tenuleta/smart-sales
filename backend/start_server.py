#!/usr/bin/env python
"""
Start Django server script
"""
import os
import sys
import django
from django.core.management import execute_from_command_line

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')

def main():
    """Start Django server"""
    print("🚀 Starting Smart Sales Django Server")
    print("=" * 50)
    
    try:
        # Setup Django
        django.setup()
        print("✅ Django setup successful")
        
        # Check database connection
        from django.db import connection
        cursor = connection.cursor()
        print("✅ Database connection successful")
        
        # Start server
        print("🌐 Starting server on http://127.0.0.1:8000")
        print("📧 Password reset emails will appear in this console")
        print("=" * 50)
        
        execute_from_command_line(['manage.py', 'runserver', '127.0.0.1:8000'])
        
    except Exception as e:
        print(f"❌ Error starting server: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()
