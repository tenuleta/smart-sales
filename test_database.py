import os
import django
import sys

# Add the backend directory to the Python path
sys.path.append('backend')

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from sales.models import Customer, Product, Sale, Inventory, UserProfile
from django.contrib.auth.models import User

def test_database():
    print("Testing database connections...")
    
    try:
        # Test basic model queries
        print(f"Users count: {User.objects.count()}")
        print(f"Customers count: {Customer.objects.count()}")
        print(f"Products count: {Product.objects.count()}")
        print(f"Sales count: {Sale.objects.count()}")
        print(f"Inventory count: {Inventory.objects.count()}")
        
        # Test if there are any products with inventory
        products_with_inventory = Product.objects.filter(inventory__isnull=False).count()
        print(f"Products with inventory: {products_with_inventory}")
        
        # Test user profiles
        profiles_count = UserProfile.objects.count()
        print(f"User profiles count: {profiles_count}")
        
        print("✅ Database tests passed!")
        return True
        
    except Exception as e:
        print(f"❌ Database error: {e}")
        return False

if __name__ == "__main__":
    test_database()
