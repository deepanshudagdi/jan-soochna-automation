import requests
import json
import pandas as pd
import time
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from urllib.parse import parse_qs
import re
from google.oauth2.credentials import Credentials
from google.oauth2 import service_account
from googleapiclient.discovery import build
import os

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('jan_soochna_automation.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class BeneficiaryData:
    """Data class to store beneficiary information"""
    aadhaar_number: str
    name: str = ""
    father_name: str = ""
    address: str = ""
    gender: str = ""
    authority: str = ""
    renewal_date: str = ""
    registration_fees: str = ""
    application_status: str = ""
    application_number: str = ""
    card_issued_date: str = ""
    benefit_name: str = ""
    amount: str = ""
    bank_name: str = ""
    debit_date: str = ""
    apply_date: str = ""
    error_message: str = ""
    fetch_status: str = "Pending"

class JanSoochnaPortalClient:
    """Client for interacting with Jan Soochna Portal"""
    
    BASE_URL = "https://jansoochna.rajasthan.gov.in"
    SEARCH_ENDPOINT = "/Services/DynamicControlsDataSet"
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36',
            'Accept': '*/*',
            'Accept-Language': 'en-US,en;q=0.9,hi;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br, zstd',
            'DNT': '1',
            'Sec-CH-UA': '"Not)A;Brand";v="8", "Chromium";v="138", "Google Chrome";v="138"',
            'Sec-CH-UA-Mobile': '?0',
            'Sec-CH-UA-Platform': '"Windows"',
            'Sec-Fetch-Dest': 'empty',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Site': 'same-origin',
            'X-Requested-With': 'XMLHttpRequest'
        })
        self.csrf_token = None
        
    def initialize_session(self) -> bool:
        """Initialize session and get CSRF token"""
        try:
            # Visit the main page to get session cookies and CSRF token
            response = self.session.get(f"{self.BASE_URL}/Services/DynamicControlsDataSet")
            if response.status_code == 200:
                # Extract CSRF token from the page
                csrf_match = re.search(r'name="__RequestVerificationToken"[^>]*value="([^"]+)"', response.text)
                if csrf_match:
                    self.csrf_token = csrf_match.group(1)
                    logger.info("Session initialized successfully")
                    return True
                else:
                    logger.error("Failed to extract CSRF token")
                    return False
            else:
                logger.error(f"Failed to initialize session: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"Error initializing session: {str(e)}")
            return False
    
    def fetch_beneficiary_data(self, aadhaar_number: str) -> BeneficiaryData:
        """Fetch beneficiary data for a given Aadhaar number"""
        beneficiary = BeneficiaryData(aadhaar_number=aadhaar_number)
        
        try:
            if not self.csrf_token:
                if not self.initialize_session():
                    beneficiary.error_message = "Failed to initialize session"
                    beneficiary.fetch_status = "Failed"
                    return beneficiary
            
            # Prepare form data
            form_data = {
                '__RequestVerificationToken': self.csrf_token,
                'serviceID': '5s6nLtXarUM=',
                'machineId': '',
                'ipAddress': '',
                '_ListDynamicControlParent[0].EncryptedID': 'AScGcOfnRUA=',
                '_ListDynamicControlParent[0].DateFormat': '',
                '_ListDynamicControlParent[0].Control_Type': 'RADIO',
                '_ListDynamicControlParent[0].EncryptedValue': '',
                '_ListDynamicControlParent[0].Submit_Sequence': '0',
                '_ListDynamicControlParent[0].English_Control_Name': 'प्रकार चुनें',
                'रजिस्ट्रेशन नंबर': '',
                'आधार नंबर': '',
                'प्रकार_चुनें': 'False',
                'जन-आधार नंबर': '',
                '_ListDynamicControlParent[1].EncryptedID': 'UEecLGeEG1g=',
                '_ListDynamicControlParent[1].DateFormat': '',
                '_ListDynamicControlParent[1].Control_Type': 'TEXTBOX',
                '_ListDynamicControlParent[1].EncryptedValue': '',
                '_ListDynamicControlParent[1].Submit_Sequence': '4',
                '_ListDynamicControlParent[1].English_Control_Name': 'आई डी नंबर दर्ज़ करें',
                '_ListDynamicControlParent[1].ControlValue': aadhaar_number,
                '_ListDynamicControlParent[2].EncryptedID': 'yXsOYFWCGD0=',
                '_ListDynamicControlParent[2].DateFormat': '',
                '_ListDynamicControlParent[2].Control_Type': 'BUTTON',
                '_ListDynamicControlParent[2].EncryptedValue': '',
                '_ListDynamicControlParent[2].Submit_Sequence': '7',
                '_ListDynamicControlParent[2].English_Control_Name': 'खोजें',
                'seletedValue': 'yXsOYFWCGD0=',
                'value': 'c2dXlstdFew=',
                'selectedClass': '08DTNHkX+SU=',
                'RequiredValue': 'false',
                'SelectedValue': f'आई डी नंबर दर्ज़ करें:{aadhaar_number}'
            }
            
            # Make the request
            response = self.session.post(
                f"{self.BASE_URL}{self.SEARCH_ENDPOINT}",
                data=form_data,
                headers={
                    'Content-Type': 'multipart/form-data; boundary=----WebKitFormBoundaryAhTrqWUP6SjhBzzF',
                    'Origin': self.BASE_URL,
                    'Referer': f"{self.BASE_URL}/Services/DynamicControlsDataSet"
                }
            )
            
            if response.status_code == 200:
                # Parse JSON response
                data = response.json()
                beneficiary = self._parse_response(aadhaar_number, data)
                beneficiary.fetch_status = "Success"
                logger.info(f"Successfully fetched data for Aadhaar: {aadhaar_number}")
                
            else:
                beneficiary.error_message = f"HTTP Error: {response.status_code}"
                beneficiary.fetch_status = "Failed"
                logger.error(f"Failed to fetch data for {aadhaar_number}: {response.status_code}")
                
        except Exception as e:
            beneficiary.error_message = str(e)
            beneficiary.fetch_status = "Failed"
            logger.error(f"Error fetching data for {aadhaar_number}: {str(e)}")
        
        return beneficiary
    
    def _parse_response(self, aadhaar_number: str, data: Dict) -> BeneficiaryData:
        """Parse the JSON response and extract beneficiary information"""
        beneficiary = BeneficiaryData(aadhaar_number=aadhaar_number)
        
        try:
            # Parse Labour data
            if 'Labour' in data and len(data['Labour']) > 0:
                labour_data = data['Labour'][0]
                beneficiary.name = labour_data.get('व्यक्ति / लाभार्थी का नाम / Beneficiary Name', '')
                beneficiary.father_name = labour_data.get('व्यक्ति / लाभार्थी के पिता का नाम / Beneficiary Father Name ', '')
                beneficiary.address = labour_data.get('व्यक्ति / लाभार्थी का पता / Address', '')
                beneficiary.gender = labour_data.get('लिंग / Gender', '')
                beneficiary.authority = labour_data.get('संबंधित प्राधिकरण / Concerned Union/Authority/Person', '')
                beneficiary.renewal_date = labour_data.get('वैधता दिनांक / Renewal Due Date', '')
                beneficiary.registration_fees = labour_data.get('आवेदन का शुल्क / Registration Fees ', '')
                beneficiary.application_status = labour_data.get('आवेदन की स्थिति / Application Status ', '')
                beneficiary.application_number = labour_data.get('आवेदन क्रमांक / Application Number ', '')
                beneficiary.card_issued_date = labour_data.get('कार्ड जारी करने की दिनांक / Card Issued Date ', '')
            
            # Parse TransactionSummary data
            for key in data.keys():
                if key.startswith('TransactionSummary_') and len(data[key]) > 0:
                    transaction_data = data[key][0]
                    if not beneficiary.application_number:
                        beneficiary.application_number = transaction_data.get('आवेदन क्रमांक / Application Number', '')
                    if not beneficiary.name:
                        beneficiary.name = transaction_data.get('लाभार्थी का नाम / Beneficiary Name', '')
                    if not beneficiary.father_name:
                        beneficiary.father_name = transaction_data.get('व्यक्ति / लाभार्थी के पिता का नाम / Beneficiary Father Name', '')
                    
                    beneficiary.apply_date = transaction_data.get('आवेदन करने की तिथि / Date of Apply', '')
                    beneficiary.benefit_name = transaction_data.get('लाभ का नाम / Name of Benefit', '')
                    beneficiary.debit_date = transaction_data.get('प्राप्त राशि की दिनांक / Date of Debit', '')
                    beneficiary.bank_name = transaction_data.get('बैंक का नाम / Bank Name', '')
                    beneficiary.amount = transaction_data.get('राशि(रुपये) / Amount(Rs)', '')
                    
                    # Use transaction status if labour status is not available
                    if not beneficiary.application_status:
                        beneficiary.application_status = transaction_data.get('आवेदन की स्थिति / Application Status ', '')
            
        except Exception as e:
            logger.error(f"Error parsing response for {aadhaar_number}: {str(e)}")
            beneficiary.error_message = f"Parsing error: {str(e)}"
        
        return beneficiary

class GoogleSheetsManager:
    """Manager for Google Sheets operations"""
    
    def __init__(self, credentials_file: str, spreadsheet_id: str):
        self.credentials_file = credentials_file
        self.spreadsheet_id = spreadsheet_id
        self.service = None
        self._initialize_service()
    
    def _initialize_service(self):
        """Initialize Google Sheets service"""
        try:
            credentials = service_account.Credentials.from_service_account_file(
                self.credentials_file,
                scopes=['https://www.googleapis.com/auth/spreadsheets']
            )
            self.service = build('sheets', 'v4', credentials=credentials)
            logger.info("Google Sheets service initialized")
        except Exception as e:
            logger.error(f"Failed to initialize Google Sheets service: {str(e)}")
            raise
    
    def read_aadhaar_numbers(self, sheet_name: str = "Sheet1", column: str = "A") -> List[str]:
        """Read Aadhaar numbers from specified sheet and column"""
        try:
            range_name = f"{sheet_name}!{column}:{column}"
            result = self.service.spreadsheets().values().get(
                spreadsheetId=self.spreadsheet_id,
                range=range_name
            ).execute()
            
            values = result.get('values', [])
            aadhaar_numbers = [row[0] for row in values if row and len(row[0].strip()) == 12 and row[0].strip().isdigit()]
            
            logger.info(f"Read {len(aadhaar_numbers)} Aadhaar numbers from {sheet_name}")
            return aadhaar_numbers
            
        except Exception as e:
            logger.error(f"Error reading Aadhaar numbers: {str(e)}")
            return []
    
    def write_beneficiary_data(self, beneficiaries: List[BeneficiaryData], sheet_name: str = "Results"):
        """Write beneficiary data to Google Sheets"""
        try:
            # Prepare headers
            headers = [
                "Aadhaar Number", "Name", "Father Name", "Address", "Gender",
                "Authority", "Renewal Date", "Registration Fees", "Application Status",
                "Application Number", "Card Issued Date", "Benefit Name", "Amount",
                "Bank Name", "Debit Date", "Apply Date", "Fetch Status", "Error Message"
            ]
            
            # Prepare data rows
            rows = [headers]
            for beneficiary in beneficiaries:
                row = [
                    beneficiary.aadhaar_number,
                    beneficiary.name,
                    beneficiary.father_name,
                    beneficiary.address,
                    beneficiary.gender,
                    beneficiary.authority,
                    beneficiary.renewal_date,
                    beneficiary.registration_fees,
                    beneficiary.application_status,
                    beneficiary.application_number,
                    beneficiary.card_issued_date,
                    beneficiary.benefit_name,
                    beneficiary.amount,
                    beneficiary.bank_name,
                    beneficiary.debit_date,
                    beneficiary.apply_date,
                    beneficiary.fetch_status,
                    beneficiary.error_message
                ]
                rows.append(row)
            
            # Clear existing data and write new data
            range_name = f"{sheet_name}!A:R"
            
            # Clear the sheet first
            self.service.spreadsheets().values().clear(
                spreadsheetId=self.spreadsheet_id,
                range=range_name
            ).execute()
            
            # Write new data
            body = {
                'values': rows
            }
            
            result = self.service.spreadsheets().values().update(
                spreadsheetId=self.spreadsheet_id,
                range=range_name,
                valueInputOption='RAW',
                body=body
            ).execute()
            
            logger.info(f"Successfully wrote {len(beneficiaries)} records to {sheet_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error writing to Google Sheets: {str(e)}")
            return False

class JanSoochnaAutomation:
    """Main automation class"""
    
    def __init__(self, credentials_file: str, spreadsheet_id: str, delay_seconds: int = 2):
        self.portal_client = JanSoochnaPortalClient()
        self.sheets_manager = GoogleSheetsManager(credentials_file, spreadsheet_id)
        self.delay_seconds = delay_seconds
        self.processed_data: List[BeneficiaryData] = []
    
    def process_batch(self, aadhaar_numbers: List[str], batch_size: int = 10) -> List[BeneficiaryData]:
        """Process a batch of Aadhaar numbers"""
        all_results = []
        
        for i in range(0, len(aadhaar_numbers), batch_size):
            batch = aadhaar_numbers[i:i + batch_size]
            logger.info(f"Processing batch {i//batch_size + 1}: {len(batch)} Aadhaar numbers")
            
            batch_results = []
            for aadhaar in batch:
                logger.info(f"Processing Aadhaar: {aadhaar}")
                result = self.portal_client.fetch_beneficiary_data(aadhaar)
                batch_results.append(result)
                
                # Add delay between requests to avoid overloading the server
                time.sleep(self.delay_seconds)
            
            all_results.extend(batch_results)
            
            # Write batch results to Google Sheets
            if batch_results:
                self.sheets_manager.write_beneficiary_data(all_results, "Results")
                logger.info(f"Batch {i//batch_size + 1} completed and saved")
        
        return all_results
    
    def run_automation(self, input_sheet: str = "Sheet1", input_column: str = "A", 
                      output_sheet: str = "Results", batch_size: int = 10):
        """Run the complete automation process"""
        logger.info("Starting Jan Soochna Portal automation")
        
        try:
            # Read Aadhaar numbers from Google Sheets
            aadhaar_numbers = self.sheets_manager.read_aadhaar_numbers(input_sheet, input_column)
            
            if not aadhaar_numbers:
                logger.warning("No valid Aadhaar numbers found in the sheet")
                return
            
            logger.info(f"Found {len(aadhaar_numbers)} Aadhaar numbers to process")
            
            # Process in batches
            results = self.process_batch(aadhaar_numbers, batch_size)
            
            # Final summary
            successful = len([r for r in results if r.fetch_status == "Success"])
            failed = len([r for r in results if r.fetch_status == "Failed"])
            
            logger.info(f"Automation completed. Successful: {successful}, Failed: {failed}")
            
            return results
            
        except Exception as e:
            logger.error(f"Error in automation: {str(e)}")
            raise

def main():
    """Main function to run the automation"""
    
    # Configuration
    CREDENTIALS_FILE = "google_sheets_credentials.json"  # Path to your Google Sheets credentials
    SPREADSHEET_ID = "1y1fnk7dGjZAg3gasp7njQHWSwAeGE-0NXNFZCrdtK_E"  # Your Google Sheets ID
    INPUT_SHEET = "Sheet1"  # Sheet containing Aadhaar numbers
    INPUT_COLUMN = "A"  # Column containing Aadhaar numbers
    OUTPUT_SHEET = "Results"  # Sheet to write results
    BATCH_SIZE = 5  # Number of requests to process in each batch
    DELAY_SECONDS = 3  # Delay between requests in seconds
    
    try:
        # Initialize automation
        automation = JanSoochnaAutomation(
            credentials_file=CREDENTIALS_FILE,
            spreadsheet_id=SPREADSHEET_ID,
            delay_seconds=DELAY_SECONDS
        )
        
        # Run automation
        results = automation.run_automation(
            input_sheet=INPUT_SHEET,
            input_column=INPUT_COLUMN,
            output_sheet=OUTPUT_SHEET,
            batch_size=BATCH_SIZE
        )
        
        print(f"Automation completed successfully! Processed {len(results)} records.")
        
    except Exception as e:
        logger.error(f"Automation failed: {str(e)}")
        print(f"Automation failed: {str(e)}")

if __name__ == "__main__":
    main()
