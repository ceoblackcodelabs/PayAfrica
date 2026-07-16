import requests
from requests.auth import HTTPBasicAuth
from decouple import config
import logging
import os
import json
import base64
from datetime import datetime

# ============================================================================
# LOGGING SETUP
# ============================================================================

logger = logging.getLogger(__name__)

# ============================================================================
# GET ACCESS TOKEN
# ============================================================================

def get_access_token():
    """Get M-Pesa access token from Safaricom API"""
    try:
        CONSUMER_KEY = config("MPESA_CONSUMER_KEY", default="")
        CONSUMER_SECRET = config("MPESA_CONSUMER_SECRET", default="")

        if not CONSUMER_KEY or not CONSUMER_SECRET:
            logger.error("Consumer credentials not configured")
            return None

        url = "https://api.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"

        logger.debug(f"Getting access token from: {url}")

        response = requests.get(
            url,
            auth=HTTPBasicAuth(CONSUMER_KEY, CONSUMER_SECRET),
            timeout=30
        )

        logger.debug(f"Token response status: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            access_token = data.get("access_token")
            if access_token:
                logger.info("Access token obtained successfully")
                return access_token
            else:
                logger.error("No access token in response")
                return None
        else:
            logger.error(f"Failed to get token: HTTP {response.status_code} - {response.text}")
            return None

    except Exception as e:
        logger.error(f"Error getting access token: {str(e)}")
        return None

# ============================================================================
# STK PUSH FUNCTION
# ============================================================================

def initiate_stk_push(phone_number, amount, account_reference, transaction_desc, metadata=None):
    """
    Sends M-Pesa STK Push request

    Args:
        phone_number (str): Phone number in format 2547XXXXXXXX
        amount (float): Amount to charge
        account_reference (str): Reference for the transaction
        transaction_desc (str): Description of the transaction
        metadata (dict): Additional metadata to store

    Returns:
        dict: Response data or None if failed
    """
    try:
        # Configuration
        BUSINESS_SHORT_CODE = config("MPESA_SHORTCODE", default="174379")
        TILL_NUMBER = config("MPESA_TILL_NUMBER", default="")
        PASSKEY = config("MPESA_PASSKEY", default="")
        CALLBACK_URL = config("MPESA_CALLBACK_URL", default="")
        ENVIRONMENT = config("MPESA_ENVIRONMENT", default="sandbox")

        # Use TILL_NUMBER if provided, otherwise use SHORTCODE
        PARTY_B = TILL_NUMBER if TILL_NUMBER else BUSINESS_SHORT_CODE
        TRANSACTION_TYPE = "CustomerBuyGoodsOnline" if TILL_NUMBER else "CustomerPayBillOnline"

        logger.debug(f"Environment: {ENVIRONMENT}")
        logger.debug(f"Business Short Code: {BUSINESS_SHORT_CODE}")
        logger.debug(f"Till Number: {TILL_NUMBER}")
        logger.debug(f"Callback URL: {CALLBACK_URL}")
        logger.debug(f"Transaction Type: {TRANSACTION_TYPE}")

        # Validate PASSKEY
        if not PASSKEY:
            logger.error("PASSKEY not configured")
            return {
                'success': False,
                'error': 'PASSKEY not configured',
                'response_code': 999
            }

        # Validate Callback URL
        if not CALLBACK_URL:
            logger.error("Callback URL not configured")
            return {
                'success': False,
                'error': 'Callback URL not configured',
                'response_code': 998
            }

        # Get access token
        ACCESS_TOKEN = get_access_token()
        if not ACCESS_TOKEN:
            logger.error("Failed to get access token")
            return {
                'success': False,
                'error': 'Failed to get access token',
                'response_code': 997
            }

        # Format phone number
        formatted_phone = format_phone_number(phone_number)
        if not formatted_phone:
            logger.error(f"Invalid phone number: {phone_number}")
            return {
                'success': False,
                'error': 'Invalid phone number format. Use 2547XXXXXXXX',
                'response_code': 996
            }

        # Generate timestamp and password
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        password_str = f"{BUSINESS_SHORT_CODE}{PASSKEY}{timestamp}"
        password = base64.b64encode(password_str.encode()).decode()

        # Prepare request
        url = "https://api.safaricom.co.ke/mpesa/stkpush/v1/processrequest"
        headers = {
            "Authorization": f"Bearer {ACCESS_TOKEN}",
            "Content-Type": "application/json"
        }

        payload = {
            "BusinessShortCode": BUSINESS_SHORT_CODE,
            "Password": password,
            "Timestamp": timestamp,
            "TransactionType": TRANSACTION_TYPE,
            "Amount": str(int(amount)),
            "PartyA": formatted_phone,
            "PartyB": PARTY_B,
            "PhoneNumber": formatted_phone,
            "CallBackURL": CALLBACK_URL,
            "AccountReference": account_reference[:12],
            "TransactionDesc": transaction_desc[:13]
        }

        logger.debug(f"STK Push Payload: {json.dumps(payload, indent=2)}")

        # Send request
        response = requests.post(url, json=payload, headers=headers, timeout=30)

        logger.debug(f"STK Push Response Status: {response.status_code}")
        logger.debug(f"STK Push Response: {response.text[:1000]}")

        if response.status_code == 200:
            data = response.json()
            if data.get('ResponseCode') == '0':
                logger.info(f"STK Push successful: {data.get('CheckoutRequestID')}")
                return {
                    'success': True,
                    'merchant_request_id': data.get('MerchantRequestID'),
                    'checkout_request_id': data.get('CheckoutRequestID'),
                    'response_code': data.get('ResponseCode'),
                    'response_description': data.get('ResponseDescription')
                }
            else:
                error_msg = data.get('ResponseDescription', 'Unknown error')
                logger.error(f"STK push failed: {error_msg}")
                return {
                    'success': False,
                    'error': error_msg,
                    'response_code': data.get('ResponseCode')
                }
        else:
            error_msg = f"HTTP Error: {response.status_code} - {response.text[:200]}"
            logger.error(error_msg)
            return {
                'success': False,
                'error': error_msg,
                'response_code': response.status_code
            }

    except Exception as e:
        error_msg = f"STK push error: {str(e)}"
        logger.error(error_msg, exc_info=True)
        return {
            'success': False,
            'error': error_msg,
            'response_code': 999
        }

# ============================================================================
# QUERY TRANSACTION STATUS
# ============================================================================

def query_transaction_status(checkout_request_id):
    """
    Query the status of an STK Push transaction

    Args:
        checkout_request_id (str): CheckoutRequestID from STK Push response

    Returns:
        dict: Status response or None if failed
    """
    try:
        BUSINESS_SHORT_CODE = config("MPESA_SHORTCODE", default="174379")
        PASSKEY = config("MPESA_PASSKEY", default="")

        if not PASSKEY:
            logger.error("PASSKEY not configured")
            return None

        ACCESS_TOKEN = get_access_token()
        if not ACCESS_TOKEN:
            logger.error("Failed to get access token")
            return None

        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        password_str = f"{BUSINESS_SHORT_CODE}{PASSKEY}{timestamp}"
        password = base64.b64encode(password_str.encode()).decode()

        url = "https://api.safaricom.co.ke/mpesa/stkpushquery/v1/query"
        headers = {
            "Authorization": f"Bearer {ACCESS_TOKEN}",
            "Content-Type": "application/json"
        }

        payload = {
            "BusinessShortCode": BUSINESS_SHORT_CODE,
            "Password": password,
            "Timestamp": timestamp,
            "CheckoutRequestID": checkout_request_id
        }

        logger.debug(f"Status Query Payload: {json.dumps(payload, indent=2)}")

        response = requests.post(url, json=payload, headers=headers, timeout=30)

        logger.debug(f"Status Query Response Status: {response.status_code}")
        logger.debug(f"Status Query Response: {response.text[:1000]}")

        if response.status_code == 200:
            data = response.json()
            result_code = data.get('ResultCode')

            if result_code == '0':
                # Payment successful
                amount = None
                transaction_id = None

                if 'CallbackMetadata' in data:
                    for item in data['CallbackMetadata']['Item']:
                        if item['Name'] == 'Amount':
                            amount = item['Value']
                        elif item['Name'] == 'MpesaReceiptNumber':
                            transaction_id = item['Value']

                logger.info(f"Transaction successful: {transaction_id}")
                return {
                    'status': 'success',
                    'result_code': result_code,
                    'result_desc': data.get('ResultDesc'),
                    'transaction_id': transaction_id,
                    'amount': amount
                }
            elif result_code in ['1037', '1032']:
                # User cancelled or timed out
                logger.warning(f"Transaction cancelled/timeout: {result_code}")
                return {
                    'status': 'cancelled',
                    'result_code': result_code,
                    'result_desc': data.get('ResultDesc', 'User cancelled or timed out')
                }
            else:
                # Other failure
                logger.error(f"Transaction failed: {result_code} - {data.get('ResultDesc')}")
                return {
                    'status': 'failed',
                    'result_code': result_code,
                    'result_desc': data.get('ResultDesc', 'Payment failed')
                }
        else:
            error_msg = f"Status query HTTP Error: {response.status_code} - {response.text[:200]}"
            logger.error(error_msg)
            return {
                'status': 'error',
                'error': error_msg
            }

    except Exception as e:
        error_msg = f"Status query error: {str(e)}"
        logger.error(error_msg, exc_info=True)
        return {
            'status': 'error',
            'error': error_msg
        }

# ============================================================================
# FORMAT PHONE NUMBER
# ============================================================================

def format_phone_number(phone):
    """
    Format phone number to M-Pesa format (2547XXXXXXXX)
    """
    # Remove any non-numeric characters
    phone = ''.join(filter(str.isdigit, phone))

    # Check if it's a Kenyan number
    if phone.startswith('0'):
        phone = '254' + phone[1:]
    elif phone.startswith('254'):
        pass  # Already in correct format
    elif phone.startswith('+254'):
        phone = phone[1:]
    else:
        # If it doesn't match any known pattern, try adding 254
        if len(phone) == 9:  # Assuming it's 7XXXXXXXX format
            phone = '254' + phone
        else:
            return None

    # Validate length and prefix
    if len(phone) != 12 or not phone.startswith('2547'):
        return None

    return phone