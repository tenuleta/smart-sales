#!/usr/bin/env python
import os
import sys
import django

# Add the backend directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

def test_product_analysis_service():
    """Test ProductAnalysisService"""
    try:
        from sales.services.product_analysis import ProductAnalysisService
        print("✅ ProductAnalysisService imported successfully")
        
        service = ProductAnalysisService()
        print("✅ ProductAnalysisService instantiated successfully")
        
        # Test classify_products_by_performance
        try:
            result = service.classify_products_by_performance('last_30_days')
            print("✅ classify_products_by_performance works")
            print(f"   Result keys: {list(result.keys())}")
        except Exception as e:
            print(f"❌ classify_products_by_performance failed: {e}")
        
        # Test get_inventory_recommendations
        try:
            result = service.get_inventory_recommendations('last_30_days')
            print("✅ get_inventory_recommendations works")
            print(f"   Result keys: {list(result.keys())}")
        except Exception as e:
            print(f"❌ get_inventory_recommendations failed: {e}")
            
    except Exception as e:
        print(f"❌ ProductAnalysisService import failed: {e}")

def test_report_service():
    """Test ReportService"""
    try:
        from sales.services.reporting import ReportService
        print("✅ ReportService imported successfully")
        
        # Test get_profit_loss_report
        try:
            result = ReportService.get_profit_loss_report(user_role='admin')
            print("✅ get_profit_loss_report works")
            print(f"   Result keys: {list(result.keys())}")
        except Exception as e:
            print(f"❌ get_profit_loss_report failed: {e}")
            
    except Exception as e:
        print(f"❌ ReportService import failed: {e}")

def test_models():
    """Test basic model queries"""
    try:
        from sales.models import Product, Inventory
        print("✅ Models imported successfully")
        
        # Test basic queries
        product_count = Product.objects.count()
        print(f"✅ Product count: {product_count}")
        
        inventory_count = Inventory.objects.count()
        print(f"✅ Inventory count: {inventory_count}")
        
        # Test low stock query
        low_stock = Product.objects.filter(
            inventory__quantity_in_stock__lte=10
        ).count()
        print(f"✅ Low stock products: {low_stock}")
        
    except Exception as e:
        print(f"❌ Model test failed: {e}")

def main():
    print("Testing backend services and models...")
    print("="*50)
    
    test_models()
    print()
    test_product_analysis_service()
    print()
    test_report_service()
    
    print("="*50)
    print("Testing completed!")

if __name__ == "__main__":
    main()
