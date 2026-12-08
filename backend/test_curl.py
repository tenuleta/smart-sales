#!/usr/bin/env python
"""
Test password reset API with curl-like functionality
"""
import urllib.request
import urllib.parse
import json

def test_password_reset_api():
    """Test the password reset API endpoint"""
    print("🧪 Testing Password Reset API")
    print("=" * 40)
    
    url = "http://127.0.0.1:8000/api/auth/request-password-reset/"
    data = {
        "email": "test@example.com"
    }
    
    # Convert data to JSON
    json_data = json.dumps(data).encode('utf-8')
    
    # Create request
    req = urllib.request.Request(
        url,
        data=json_data,
        headers={
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        },
        method='POST'
    )
    
    try:
        print(f"📤 Making POST request to: {url}")
        print(f"📝 Data: {data}")
        
        with urllib.request.urlopen(req) as response:
            response_data = response.read().decode('utf-8')
            status_code = response.getcode()
            
            print(f"✅ Status Code: {status_code}")
            print(f"📄 Response: {response_data}")
            
            if status_code == 200:
                print("🎉 Password reset API is working!")
                return True
            else:
                print("❌ Unexpected status code")
                return False
                
    except urllib.error.HTTPError as e:
        print(f"❌ HTTP Error: {e.code}")
        print(f"📄 Error Response: {e.read().decode('utf-8')}")
        return False
    except urllib.error.URLError as e:
        print(f"❌ URL Error: {e.reason}")
        print("💡 Make sure Django server is running on 127.0.0.1:8000")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_password_reset_api()
    if success:
        print("\n✅ API test passed! The backend is working correctly.")
        print("🔍 If frontend is still failing, check browser console for errors.")
    else:
        print("\n❌ API test failed.")
