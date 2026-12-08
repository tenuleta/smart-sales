#!/usr/bin/env python3
"""
Test script to verify VAT calculation functionality
"""
import requests
import json

# Configuration
BASE_URL = 'http://127.0.0.1:8000'
LOGIN_URL = f'{BASE_URL}/api/auth/login/'
SALES_URL = f'{BASE_URL}/api/sales/'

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

def test_vat_calculation():
    """Test VAT calculation in sales"""
    token = login()
    if not token:
        return
    
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    
    # First, get existing sales to see the VAT fields
    print("=== Testing existing sales VAT display ===")
    response = requests.get(SALES_URL, headers=headers)
    if response.status_code == 200:
        sales = response.json()
        if sales:
            sale = sales[0]  # Get first sale
            print(f"Sale ID: {sale.get('id')}")
            print(f"Subtotal: {sale.get('subtotal', 'N/A')}")
            print(f"VAT Rate: {sale.get('vat_rate', 'N/A')}")
            print(f"VAT Amount: {sale.get('vat_amount', 'N/A')}")
            print(f"Total: {sale.get('total', 'N/A')}")
            print()
        else:
            print("No existing sales found")
    else:
        print(f"Failed to fetch sales: {response.text}")
    
    # Test creating a new sale (if we have customers and products)
    print("=== Testing new sale creation with VAT ===")
    
    # Get customers
    customers_response = requests.get(f'{BASE_URL}/api/customers/', headers=headers)
    products_response = requests.get(f'{BASE_URL}/api/products/', headers=headers)
    
    if customers_response.status_code == 200 and products_response.status_code == 200:
        customers = customers_response.json()
        products = products_response.json()
        
        if customers and products:
            # Create a test sale
            sale_data = {
                'customer': customers[0]['id'],
                'employee': 4,  # admin user ID
                'payment_method': 'Cash',
                'notes': 'Test sale for VAT calculation',
                'items': [
                    {
                        'product': products[0]['id'],
                        'quantity': 2,
                        'price': 100.00
                    }
                ]
            }
            
            print(f"Creating sale with items: {sale_data['items']}")
            print(f"Expected subtotal: 200.00")
            print(f"Expected VAT (15%): 30.00")
            print(f"Expected total: 230.00")
            print()
            
            response = requests.post(SALES_URL, json=sale_data, headers=headers)
            if response.status_code == 201:
                created_sale = response.json()
                print("✅ Sale created successfully!")
                print(f"Sale ID: {created_sale.get('id')}")
                print(f"Subtotal: {created_sale.get('subtotal')}")
                print(f"VAT Rate: {created_sale.get('vat_rate')}")
                print(f"VAT Amount: {created_sale.get('vat_amount')}")
                print(f"Total: {created_sale.get('total')}")
                
                # Verify calculations
                expected_subtotal = 200.00
                expected_vat = 30.00
                expected_total = 230.00
                
                actual_subtotal = float(created_sale.get('subtotal', 0))
                actual_vat = float(created_sale.get('vat_amount', 0))
                actual_total = float(created_sale.get('total', 0))
                
                print("\n=== Verification ===")
                print(f"Subtotal: Expected {expected_subtotal}, Got {actual_subtotal} {'✅' if abs(actual_subtotal - expected_subtotal) < 0.01 else '❌'}")
                print(f"VAT: Expected {expected_vat}, Got {actual_vat} {'✅' if abs(actual_vat - expected_vat) < 0.01 else '❌'}")
                print(f"Total: Expected {expected_total}, Got {actual_total} {'✅' if abs(actual_total - expected_total) < 0.01 else '❌'}")
                
            else:
                print(f"❌ Failed to create sale: {response.text}")
        else:
            print("No customers or products available for testing")
    else:
        print("Failed to fetch customers or products")

if __name__ == '__main__':
    test_vat_calculation()
