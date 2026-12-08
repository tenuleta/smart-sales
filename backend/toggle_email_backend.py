#!/usr/bin/env python
"""
Toggle between console and SMTP email backends for Smart Sales
"""
import os

def toggle_email_backend():
    """Toggle between console and SMTP email backends"""
    env_file = '.env'
    
    if not os.path.exists(env_file):
        print("❌ .env file not found!")
        return False
    
    # Read current .env file
    with open(env_file, 'r') as f:
        lines = f.readlines()
    
    # Find EMAIL_BACKEND line
    backend_line_index = None
    current_backend = None
    
    for i, line in enumerate(lines):
        if line.startswith('EMAIL_BACKEND='):
            backend_line_index = i
            current_backend = line.strip().split('=')[1]
            break
    
    if backend_line_index is None:
        print("❌ EMAIL_BACKEND not found in .env file!")
        return False
    
    print("🔧 Current Email Configuration")
    print("=" * 40)
    print(f"Current Backend: {current_backend}")
    
    # Determine new backend
    if 'console' in current_backend:
        new_backend = 'django.core.mail.backends.smtp.EmailBackend'
        mode = 'SMTP (Real Email Delivery)'
    else:
        new_backend = 'django.core.mail.backends.console.EmailBackend'
        mode = 'Console (Development Mode)'
    
    print(f"New Backend: {new_backend}")
    print(f"Mode: {mode}")
    
    # Ask for confirmation
    response = input(f"\nSwitch to {mode}? (y/N): ").strip().lower()
    
    if response not in ['y', 'yes']:
        print("❌ Operation cancelled.")
        return False
    
    # Update the line
    lines[backend_line_index] = f'EMAIL_BACKEND={new_backend}\n'
    
    # Write back to file
    with open(env_file, 'w') as f:
        f.writelines(lines)
    
    print(f"✅ Email backend switched to: {mode}")
    print("⚠️  Please restart the Django server for changes to take effect!")
    
    if 'smtp' in new_backend:
        print("\n📧 SMTP Mode Enabled:")
        print("   - Emails will be sent to real email addresses")
        print("   - Make sure Gmail SMTP credentials are correct")
        print("   - Check recipient email inboxes for emails")
    else:
        print("\n🖥️  Console Mode Enabled:")
        print("   - Emails will appear in Django server console")
        print("   - No real emails will be sent")
        print("   - Good for development and testing")
    
    return True

def show_current_config():
    """Show current email configuration"""
    env_file = '.env'
    
    if not os.path.exists(env_file):
        print("❌ .env file not found!")
        return
    
    print("📧 Current Email Configuration")
    print("=" * 40)
    
    with open(env_file, 'r') as f:
        for line in f:
            if line.startswith('EMAIL_'):
                key, value = line.strip().split('=', 1)
                if 'PASSWORD' in key:
                    value = '*' * len(value) if value else 'Not set'
                print(f"{key}: {value}")

def main():
    """Main function"""
    print("🚀 Smart Sales Email Backend Toggle")
    print("=" * 50)
    
    show_current_config()
    print("\n" + "=" * 50)
    
    success = toggle_email_backend()
    
    if success:
        print("\n🎉 Email backend configuration updated successfully!")
    else:
        print("\n❌ Failed to update email backend configuration.")

if __name__ == "__main__":
    main()
