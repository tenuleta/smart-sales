#!/usr/bin/env python
"""
Debug environment variable loading
"""
import os
from decouple import config

def debug_env_loading():
    """Debug how environment variables are being loaded"""
    print("🔍 Debugging Environment Variable Loading")
    print("=" * 50)
    
    # Check if .env file exists
    env_file = '.env'
    if os.path.exists(env_file):
        print("✅ .env file exists")
        
        # Read .env file directly
        print("\n📄 .env file contents (relevant lines):")
        with open(env_file, 'r') as f:
            for line_num, line in enumerate(f, 1):
                if 'FRONTEND_URL' in line or 'SITE_URL' in line:
                    print(f"   Line {line_num}: {line.strip()}")
    else:
        print("❌ .env file not found!")
        return False
    
    # Test decouple config loading
    print("\n🔧 Testing decouple config loading:")
    try:
        frontend_url = config('FRONTEND_URL', default='NOT_FOUND')
        site_url = config('SITE_URL', default='NOT_FOUND')
        
        print(f"   FRONTEND_URL: {frontend_url}")
        print(f"   SITE_URL: {site_url}")
        
        if 'localhost:3002' in frontend_url:
            print("✅ decouple is loading the correct FRONTEND_URL")
            return True
        else:
            print("❌ decouple is NOT loading the correct FRONTEND_URL")
            return False
            
    except Exception as e:
        print(f"❌ Error loading config: {str(e)}")
        return False

def fix_env_loading():
    """Try to fix environment loading by clearing cache"""
    print("\n🔧 Attempting to fix environment loading...")
    
    # Clear any cached environment variables
    if 'FRONTEND_URL' in os.environ:
        del os.environ['FRONTEND_URL']
        print("✅ Cleared FRONTEND_URL from os.environ")
    
    if 'SITE_URL' in os.environ:
        del os.environ['SITE_URL']
        print("✅ Cleared SITE_URL from os.environ")
    
    # Force reload decouple
    try:
        from decouple import config
        frontend_url = config('FRONTEND_URL', default='NOT_FOUND')
        print(f"🔄 Reloaded FRONTEND_URL: {frontend_url}")
        
        if 'localhost:3002' in frontend_url:
            print("✅ Environment loading fixed!")
            return True
        else:
            print("❌ Environment loading still not working")
            return False
    except Exception as e:
        print(f"❌ Error reloading config: {str(e)}")
        return False

def main():
    """Main debug function"""
    print("🚀 Environment Variable Debug Tool")
    print("=" * 60)
    
    # Debug current loading
    loading_ok = debug_env_loading()
    
    if not loading_ok:
        print("\n" + "=" * 60)
        fix_ok = fix_env_loading()
        
        if fix_ok:
            print("\n🎉 Environment loading has been fixed!")
            print("💡 Restart the Django server to apply changes.")
        else:
            print("\n❌ Could not fix environment loading.")
            print("💡 Try manually restarting the Django server.")
    else:
        print("\n🎉 Environment loading is working correctly!")
    
    return loading_ok

if __name__ == "__main__":
    main()
