#!/usr/bin/env python
import os
import sys
import django

# Add the backend directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from django.test import Client
from django.contrib.auth.models import User
from rest_framework_simplejwt.tokens import RefreshToken

def get_auth_headers():
    """Get authentication headers for testing"""
    try:
        user = User.objects.get(username='bacha')
        refresh = RefreshToken.for_user(user)
        access_token = str(refresh.access_token)
        return {'HTTP_AUTHORIZATION': f'Bearer {access_token}'}
    except User.DoesNotExist:
        print("User 'bacha' not found")
        return None

def test_endpoint(client, endpoint, description, headers):
    """Test a specific endpoint"""
    print(f"\n{'='*50}")
    print(f"Testing: {description}")
    print(f"Endpoint: {endpoint}")
    print(f"{'='*50}")
    
    try:
        response = client.get(endpoint, **headers)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            print(f"✅ SUCCESS")
            if hasattr(response, 'json'):
                data = response.json()
                print(f"Response keys: {list(data.keys()) if isinstance(data, dict) else 'Not a dict'}")
        else:
            print(f"❌ FAILED")
            print(f"Response: {response.content.decode()[:500]}")
            
    except Exception as e:
        print(f"❌ ERROR: {e}")

def main():
    print("Testing failing endpoints directly...")
    
    client = Client()
    headers = get_auth_headers()
    
    if not headers:
        print("Failed to get authentication headers")
        return
    
    print(f"✅ Got authentication headers")
    
    # Test endpoints that are failing
    endpoints_to_test = [
        ("/api/products/low_stock_alerts/", "Low Stock Alerts"),
        ("/api/out-of-stock/", "Out of Stock Products"),
        ("/api/reports/financial/?type=profit_loss", "Financial Report - P&L"),
        ("/api/products/performance/?period=last_30_days", "Product Performance"),
        ("/api/products/recommendations/?period=last_30_days", "Product Recommendations"),
    ]
    
    for endpoint, description in endpoints_to_test:
        test_endpoint(client, endpoint, description, headers)
    
    print(f"\n{'='*50}")
    print("Testing completed!")
    print(f"{'='*50}")

if __name__ == "__main__":
    main()
