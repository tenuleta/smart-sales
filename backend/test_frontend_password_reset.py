#!/usr/bin/env python
"""
Test the frontend password reset API endpoint
"""
import urllib.request
import urllib.parse
import json

def test_frontend_password_reset():
    """Test the password reset API that the frontend calls"""
    print("🧪 Testing Frontend Password Reset API")
    print("=" * 50)
    
    # Test with a real email that exists in the database
    test_email = "bachacode5@gmail.com"
    
    url = "http://127.0.0.1:8000/api/auth/request-password-reset/"
    data = {"email": test_email}
    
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
        print(f"📝 Email: {test_email}")
        
        with urllib.request.urlopen(req) as response:
            response_data = response.read().decode('utf-8')
            status_code = response.getcode()
            
            print(f"✅ Status Code: {status_code}")
            print(f"📄 Response: {response_data}")
            
            if status_code == 200:
                print("🎉 Frontend password reset API is working!")
                print("📧 A real email should have been sent to the recipient!")
                print("💡 Check the email inbox for the password reset email.")
                return True
            else:
                print("❌ Unexpected status code")
                return False
                
    except urllib.error.HTTPError as e:
        print(f"❌ HTTP Error: {e.code}")
        error_response = e.read().decode('utf-8')
        print(f"📄 Error Response: {error_response}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_frontend_password_reset()
    if success:
        print("\n✅ Frontend password reset test passed!")
        print("🔥 The forgot password functionality should now work in the frontend!")
    else:
        print("\n❌ Frontend password reset test failed.")
