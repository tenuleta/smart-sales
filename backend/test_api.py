#!/usr/bin/env python3
"""
Simple test to check if we have data in the database
"""
import os
import sys
import django

# Add the backend directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from sales.models import Product, Forecast, Inventory, User

def test_database():
    print("=== Database Test ===")
    
    # Check products
    products = Product.objects.all()
    print(f"Products in database: {products.count()}")
    for product in products[:5]:  # Show first 5
        print(f"  - {product.name} (ID: {product.id})")
    
    # Check forecasts
    forecasts = Forecast.objects.all()
    print(f"\nForecasts in database: {forecasts.count()}")
    for forecast in forecasts[:3]:  # Show first 3
        print(f"  - {forecast.product.name}: {forecast.predicted_quantity} units on {forecast.forecast_date}")
    
    # Check inventory
    inventory = Inventory.objects.all()
    print(f"\nInventory records: {inventory.count()}")
    for inv in inventory[:3]:  # Show first 3
        print(f"  - {inv.product.name}: {inv.quantity_in_stock} in stock")
    
    # Check users
    users = User.objects.all()
    print(f"\nUsers in database: {users.count()}")
    for user in users[:3]:  # Show first 3
        print(f"  - {user.username} ({'active' if user.is_active else 'inactive'})")

if __name__ == "__main__":
    test_database()
