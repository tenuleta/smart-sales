#!/usr/bin/env python3
"""
Test script to verify sale creation with VAT calculation
"""
import requests
import json

# Configuration
BASE_URL = 'http://127.0.0.1:8000'
LOGIN_URL = f'{BASE_URL}/api/auth/login/'
SALES_URL = f'{BASE_URL}/api/sales/'
CUSTOMERS_URL = f'{BASE_URL}/api/customers/'
PRODUCTS_URL = f'{BASE_URL}/api/products/'

# Test credentials
USERNAME = 'admin'
PASSWORD = 'admin123'

def login():
    """Login and get access token"""
    data = {
        'username': USERNAME,
        'password': PASSWORD
    }
    
    response = requests.post(LOGIN_URL, json=data)
    if response.status_code == 200:
        result = response.json()
        return result['access']
    else:
        print(f"Login failed: {response.text}")
        return None

def test_sale_creation():
    """Test creating a new sale with VAT calculation"""
    token = login()
    if not token:
        return
    
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    
    # Get customers and products
    customers_response = requests.get(CUSTOMERS_URL, headers=headers)
    products_response = requests.get(PRODUCTS_URL, headers=headers)
    
    if customers_response.status_code != 200 or products_response.status_code != 200:
        print("Failed to fetch customers or products")
        return
    
    customers = customers_response.json()
    products = products_response.json()
    
    if not customers or not products:
        print("No customers or products available")
        return
    
    # Create test sale data
    sale_data = {
        'customer': customers[0]['id'],
        'employee': 4,  # admin user ID
        'payment_method': 'Cash',
        'notes': 'Test sale for VAT debugging',
        'items': [
            {
                'product': products[0]['id'],
                'quantity': 2,
                'price': 100.00
            },
            {
                'product': products[1]['id'] if len(products) > 1 else products[0]['id'],
                'quantity': 1,
                'price': 50.00
            }
        ]
    }
    
    print("=== Creating Test Sale ===")
    print(f"Customer: {customers[0]['name']}")
    print(f"Items: {len(sale_data['items'])}")
    print(f"Expected subtotal: 250.00")
    print(f"Expected VAT (15%): 37.50")
    print(f"Expected total: 287.50")
    print()
    
    # Create the sale
    response = requests.post(SALES_URL, json=sale_data, headers=headers)
    
    print(f"Response Status: {response.status_code}")
    print(f"Response Headers: {dict(response.headers)}")
    
    if response.status_code == 201:
        created_sale = response.json()
        print("✅ Sale created successfully!")
        print(f"Sale ID: {created_sale.get('id')}")
        print(f"Subtotal: {created_sale.get('subtotal')}")
        print(f"VAT Rate: {created_sale.get('vat_rate')}")
        print(f"VAT Amount: {created_sale.get('vat_amount')}")
        print(f"Total: {created_sale.get('total')}")
        
        # Verify calculations
        expected_subtotal = 250.00
        expected_vat = 37.50
        expected_total = 287.50
        
        actual_subtotal = float(created_sale.get('subtotal', 0))
        actual_vat = float(created_sale.get('vat_amount', 0))
        actual_total = float(created_sale.get('total', 0))
        
        print("\n=== Verification ===")
        print(f"Subtotal: Expected {expected_subtotal}, Got {actual_subtotal} {'✅' if abs(actual_subtotal - expected_subtotal) < 0.01 else '❌'}")
        print(f"VAT: Expected {expected_vat}, Got {actual_vat} {'✅' if abs(actual_vat - expected_vat) < 0.01 else '❌'}")
        print(f"Total: Expected {expected_total}, Got {actual_total} {'✅' if abs(actual_total - expected_total) < 0.01 else '❌'}")
        
    else:
        print("❌ Sale creation failed!")
        print(f"Response: {response.text}")
        
        # Try to parse error details
        try:
            error_data = response.json()
            print(f"Error details: {json.dumps(error_data, indent=2)}")
        except:
            pass

if __name__ == '__main__':
    test_sale_creation()
