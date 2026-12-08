import requests
import json

# Test Django server connection
def test_dashboard_connection():
    try:
        # Test basic server connection
        response = requests.get('http://127.0.0.1:8000/api/auth/test/', timeout=5)
        print(f"Server connection test: {response.status_code}")
        
        # Test login endpoint
        login_data = {
            'username': 'admin',
            'password': 'admin123'
        }
        
        login_response = requests.post('http://127.0.0.1:8000/api/auth/login/', 
                                     json=login_data, timeout=10)
        print(f"Login test: {login_response.status_code}")
        
        if login_response.status_code == 200:
            token_data = login_response.json()
            access_token = token_data.get('access')
            
            # Test dashboard with token
            headers = {'Authorization': f'Bearer {access_token}'}
            dashboard_response = requests.get('http://127.0.0.1:8000/api/dashboard/', 
                                            headers=headers, timeout=10)
            print(f"Dashboard test: {dashboard_response.status_code}")
            
            if dashboard_response.status_code == 200:
                print("✅ Dashboard API working correctly")
                return True
            else:
                print(f"❌ Dashboard API failed: {dashboard_response.text}")
        else:
            print(f"❌ Login failed: {login_response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to Django server on port 8000")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    return False

if __name__ == "__main__":
    print("Testing Django server connection...")
    test_dashboard_connection()
