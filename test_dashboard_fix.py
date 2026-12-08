#!/usr/bin/env python3
"""
Test the forecast dashboard API after fixing the timezone import issue
"""
import os
import sys
import django

# Add the backend directory to the Python path
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'backend'))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from sales.models import Product, Forecast, User
from sales.views import ForecastViewSet
from django.test import RequestFactory
from django.contrib.auth.models import AnonymousUser
from rest_framework.test import force_authenticate

def test_dashboard_endpoint():
    print("Testing Forecast Dashboard API after fix...")
    print("=" * 50)
    
    try:
        # Get a product to test with
        products = Product.objects.all()
        if not products.exists():
            print("❌ No products found in database")
            return False
            
        product = products.first()
        print(f"✓ Testing with product: {product.name} (ID: {product.id})")
        
        # Create a test user (admin)
        user = User.objects.filter(is_superuser=True).first()
        if not user:
            user = User.objects.first()
        
        if not user:
            print("❌ No users found in database")
            return False
            
        print(f"✓ Testing with user: {user.username}")
        
        # Create a request factory
        factory = RequestFactory()
        request = factory.get(f'/api/forecasts/dashboard/{product.id}/')
        
        # Authenticate the request
        force_authenticate(request, user=user)
        
        # Create the viewset and call the dashboard action
        viewset = ForecastViewSet()
        viewset.request = request
        viewset.format_kwarg = None
        
        try:
            response = viewset.dashboard(request, product_id=str(product.id))
            
            if response.status_code == 200:
                print("✅ Dashboard API working successfully!")
                data = response.data
                print(f"✓ Product: {data.get('product', {}).get('name', 'N/A')}")
                print(f"✓ Current Stock: {data.get('product', {}).get('current_stock', 'N/A')}")
                print(f"✓ Forecast Data Points: {len(data.get('forecast_data', []))}")
                print(f"✓ Best Case: {data.get('summary', {}).get('best_case', 'N/A')}")
                print(f"✓ Average Case: {data.get('summary', {}).get('average_case', 'N/A')}")
                print(f"✓ Worst Case: {data.get('summary', {}).get('worst_case', 'N/A')}")
                print(f"✓ Confidence Level: {data.get('summary', {}).get('confidence_level', 'N/A')}")
                print(f"✓ Reorder Alert: {data.get('reorder_alert', {}).get('show_alert', 'N/A')}")
                
                if data.get('forecast_data'):
                    print("\n✓ Sample forecast data:")
                    for i, forecast in enumerate(data['forecast_data'][:3]):
                        print(f"   - {forecast.get('date')}: {forecast.get('predicted_quantity')} units")
                else:
                    print("ℹ️  No forecast data available (this is normal if no forecasts exist)")
                
                return True
            else:
                print(f"❌ Dashboard API returned status {response.status_code}")
                print(f"Response: {response.data}")
                return False
                
        except Exception as e:
            print(f"❌ Error calling dashboard API: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
            
    except Exception as e:
        print(f"❌ Setup error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_dashboard_endpoint()
    print("\n" + "=" * 50)
    if success:
        print("✅ Fix successful! The dashboard API is working.")
        print("\nNow try accessing the frontend:")
        print("1. Open http://localhost:3000")
        print("2. Login with your credentials")
        print("3. Navigate to Forecast > Dashboard")
        print("4. Select a product from the dropdown")
    else:
        print("❌ There are still issues with the API.")
        print("Check the error messages above for more details.")
