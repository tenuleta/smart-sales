#!/usr/bin/env python
"""
Test the customer behavior analytics endpoint
"""
import urllib.request
import json

BASE_URL = "http://127.0.0.1:8000"

def get_auth_token():
    """Get authentication token"""
    login_data = {
        'username': 'bacha',
        'password': 'bacha123'
    }
    
    try:
        data = json.dumps(login_data).encode('utf-8')
        req = urllib.request.Request(f"{BASE_URL}/api/auth/login/", data=data)
        req.add_header('Content-Type', 'application/json')
        
        with urllib.request.urlopen(req) as response:
            if response.status == 200:
                result = json.loads(response.read().decode())
                return result.get('access')
            else:
                print(f"Login failed: {response.status}")
                return None
    except Exception as e:
        print(f"Login error: {e}")
        return None

def test_behavior_analytics(customer_id, token):
    """Test behavior analytics endpoint"""
    print(f"\n{'='*60}")
    print(f"Testing Customer Behavior Analytics")
    print(f"Customer ID: {customer_id}")
    print(f"Endpoint: /api/customers/{customer_id}/behavior/")
    print(f"{'='*60}")
    
    try:
        req = urllib.request.Request(f"{BASE_URL}/api/customers/{customer_id}/behavior/")
        req.add_header('Authorization', f'Bearer {token}')
        req.add_header('Content-Type', 'application/json')
        
        with urllib.request.urlopen(req) as response:
            status = response.status
            data = response.read().decode()
            
            print(f"Status Code: {status}")
            
            if status == 200:
                print(f"✅ SUCCESS")
                try:
                    json_data = json.loads(data)
                    print(f"Response keys: {list(json_data.keys())}")
                    if 'basic_stats' in json_data:
                        print(f"Basic stats: {json_data['basic_stats']}")
                    if 'purchase_timeline' in json_data:
                        print(f"Purchase timeline entries: {len(json_data['purchase_timeline'])}")
                except json.JSONDecodeError:
                    print(f"Response (first 200 chars): {data[:200]}")
            else:
                print(f"❌ FAILED")
                print(f"Response: {data[:500]}")
                
    except urllib.error.HTTPError as e:
        print(f"❌ HTTP ERROR: {e.code}")
        error_response = e.read().decode()
        print(f"Error Response: {error_response}")
    except Exception as e:
        print(f"❌ ERROR: {e}")

def get_customers(token):
    """Get list of customers to test with"""
    try:
        req = urllib.request.Request(f"{BASE_URL}/api/customers/")
        req.add_header('Authorization', f'Bearer {token}')
        req.add_header('Content-Type', 'application/json')
        
        with urllib.request.urlopen(req) as response:
            if response.status == 200:
                data = json.loads(response.read().decode())
                return data[:3]  # Return first 3 customers for testing
            else:
                print(f"Failed to get customers: {response.status}")
                return []
    except Exception as e:
        print(f"Error getting customers: {e}")
        return []

def main():
    print("Testing Customer Behavior Analytics...")
    
    # Get authentication token
    token = get_auth_token()
    if not token:
        print("Failed to get authentication token")
        return
    
    print(f"✅ Got authentication token")
    
    # Get customers to test with
    customers = get_customers(token)
    if not customers:
        print("No customers found to test with")
        return
    
    print(f"Found {len(customers)} customers to test with")
    
    # Test behavior analytics for each customer
    for customer in customers:
        test_behavior_analytics(customer['id'], token)
    
    print(f"\n{'='*60}")
    print("Testing completed!")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
