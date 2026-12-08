#!/usr/bin/env python3
"""
Smart Sales Service Starter
This script helps start and monitor the Django backend and React frontend services.
"""
import subprocess
import sys
import time
import requests
import os
from pathlib import Path

def check_backend_health():
    """Check if Django backend is running and healthy"""
    try:
        response = requests.get('http://127.0.0.1:8000/', timeout=5)
        return response.status_code == 200
    except:
        return False

def check_frontend_health():
    """Check if React frontend is running"""
    try:
        response = requests.get('http://localhost:3002/', timeout=5)
        return response.status_code == 200
    except:
        return False

def start_backend():
    """Start Django backend server"""
    print("🚀 Starting Django backend server...")
    backend_dir = Path(__file__).parent / 'backend'
    
    if not backend_dir.exists():
        print("❌ Backend directory not found!")
        return None
    
    try:
        # Start Django server
        process = subprocess.Popen(
            [sys.executable, 'manage.py', 'runserver', '8000'],
            cwd=backend_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        
        # Wait a moment for server to start
        time.sleep(3)
        
        if check_backend_health():
            print("✅ Django backend started successfully on http://127.0.0.1:8000/")
            return process
        else:
            print("❌ Django backend failed to start properly")
            return None
            
    except Exception as e:
        print(f"❌ Error starting Django backend: {e}")
        return None

def start_frontend():
    """Start React frontend server"""
    print("🚀 Starting React frontend server...")
    frontend_dir = Path(__file__).parent / 'frontend'
    
    if not frontend_dir.exists():
        print("❌ Frontend directory not found!")
        return None
    
    try:
        # Start React server
        process = subprocess.Popen(
            ['npm', 'start'],
            cwd=frontend_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        
        # Wait for React to compile and start
        print("⏳ Waiting for React to compile...")
        time.sleep(15)
        
        if check_frontend_health():
            print("✅ React frontend started successfully on http://localhost:3002/")
            return process
        else:
            print("⚠️  React frontend may still be starting up...")
            return process
            
    except Exception as e:
        print(f"❌ Error starting React frontend: {e}")
        return None

def main():
    """Main function to start services"""
    print("🔧 Smart Sales Service Starter")
    print("=" * 40)
    
    # Check current status
    print("📊 Checking current service status...")
    backend_running = check_backend_health()
    frontend_running = check_frontend_health()
    
    print(f"Backend (Django): {'✅ Running' if backend_running else '❌ Not running'}")
    print(f"Frontend (React): {'✅ Running' if frontend_running else '❌ Not running'}")
    print()
    
    # Start services if needed
    backend_process = None
    frontend_process = None
    
    if not backend_running:
        backend_process = start_backend()
    else:
        print("✅ Django backend already running")
    
    if not frontend_running:
        frontend_process = start_frontend()
    else:
        print("✅ React frontend already running")
    
    print()
    print("🎉 Service startup complete!")
    print("📱 Frontend: http://localhost:3002/")
    print("🔧 Backend API: http://127.0.0.1:8000/")
    print("📚 Admin Panel: http://127.0.0.1:8000/admin/")
    print()
    print("💡 Tip: Keep this terminal open to monitor the services")
    print("Press Ctrl+C to stop monitoring")
    
    # Monitor services
    try:
        while True:
            time.sleep(30)  # Check every 30 seconds
            
            backend_ok = check_backend_health()
            frontend_ok = check_frontend_health()
            
            if not backend_ok:
                print("⚠️  Backend health check failed!")
            if not frontend_ok:
                print("⚠️  Frontend health check failed!")
                
    except KeyboardInterrupt:
        print("\n👋 Monitoring stopped. Services may still be running.")
        print("Use Ctrl+C in their respective terminals to stop them.")

if __name__ == '__main__':
    main()
