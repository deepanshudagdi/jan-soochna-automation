"""
Setup script for Jan Soochna Portal Automation
Run this script to set up the project dependencies and configuration
"""

import os
import json
import subprocess
import sys

def install_requirements():
    """Install required packages"""
    print("Installing required packages...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✓ Requirements installed successfully")
    except subprocess.CalledProcessError as e:
        print(f"✗ Failed to install requirements: {e}")
        return False
    return True

def create_credentials_template():
    """Create template for Google Sheets credentials"""
    credentials_template = {
        "type": "service_account",
        "project_id": "your-project-id",
        "private_key_id": "your-private-key-id",
        "private_key": "-----BEGIN PRIVATE KEY-----\nYOUR_PRIVATE_KEY\n-----END PRIVATE KEY-----\n",
        "client_email": "your-service-account@your-project.iam.gserviceaccount.com",
        "client_id": "your-client-id",
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
        "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
        "client_x509_cert_url": "https://www.googleapis.com/robot/v1/metadata/x509/your-service-account%40your-project.iam.gserviceaccount.com"
    }
    
    if not os.path.exists("google_sheets_credentials.json"):
        with open("google_sheets_credentials_template.json", "w") as f:
            json.dump(credentials_template, f, indent=2)
        print("✓ Created google_sheets_credentials_template.json")
        print("  → Fill in your actual Google Sheets service account credentials")
    else:
        print("✓ Google Sheets credentials file already exists")

def create_directories():
    """Create necessary directories"""
    directories = ["logs", "data", "config"]
    for directory in directories:
        if not os.path.exists(directory):
            os.makedirs(directory)
            print(f"✓ Created directory: {directory}")

def main():
    """Main setup function"""
    print("Setting up Jan Soochna Portal Automation...")
    print("=" * 50)
    
    # Install requirements
    if not install_requirements():
        return
    
    # Create directories
    create_directories()
    
    # Create credentials template
    create_credentials_template()
    
    print("\n" + "=" * 50)
    print("Setup completed successfully!")
    print("\nNext steps:")
    print("1. Fill in your Google Sheets credentials in google_sheets_credentials.json")
    print("2. Update the SPREADSHEET_ID in config.json or main script")
    print("3. Put your Aadhaar numbers in column A of your Google Sheet")
    print("4. Run: python jan_soochna_automation.py")

if __name__ == "__main__":
    main()