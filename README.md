# PayAfrica - M-Pesa STK Push API

<p align="center">
  <img src="https://img.shields.io/badge/Django-4.2-green.svg" alt="Django 4.2">
  <img src="https://img.shields.io/badge/M--Pesa-Production-blue.svg" alt="M-Pesa Production">
  <img src="https://img.shields.io/badge/License-MIT-yellow.svg" alt="License MIT">
  <img src="https://img.shields.io/badge/Version-1.0.0-orange.svg" alt="Version 1.0.0">
  <img src="https://img.shields.io/badge/API-RESTful-red.svg" alt="RESTful API">
  <img src="https://img.shields.io/badge/Python-3.8+-brightgreen.svg" alt="Python 3.8+">
</p>

<p align="center">
  <strong>Complete STK Push API for Safaricom M-Pesa Integration</strong><br>
  <em>Ready for Production - Secure - Scalable</em>
</p>

---

## Table of Contents

- [Features](#features)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [API Endpoints](#api-endpoints)
- [Testing](#testing)
- [Project Structure](#project-structure)
- [Usage Examples](#usage-examples)
- [Error Handling](#error-handling)
- [Security](#security)
- [FAQ](#faq)
- [Contributing](#contributing)
- [License](#license)

---

## Features

- **STK Push Initiation** - Send M-Pesa payment requests to customers
- **Transaction Status Check** - Query payment status in real-time
- **Callback Handling** - Process M-Pesa callbacks automatically
- **Transaction Storage** - Store all transactions with full details
- **RESTful API** - Clean, well-documented API endpoints
- **CSRF Protection** - Secure API with CSRF protection
- **CORS Support** - Cross-origin resource sharing enabled
- **Logging** - Comprehensive logging for debugging
- **Test Suite** - Complete testing interface with UI
- **Admin Panel** - Django admin interface for management

---

## Prerequisites

Before you begin, ensure you have the following installed:

- Python 3.8 or higher
- Django 4.2 or higher
- pip (Python package manager)
- Git
- A Safaricom Daraja API account
- M-Pesa credentials (Consumer Key, Consumer Secret, Passkey)
- SSL certificate for production (HTTPS)

---

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/payafrica.git
cd payafrica
2. Create Virtual Environment
Linux/Mac:

bash
python -m venv venv
source venv/bin/activate
Windows:

bash
python -m venv venv
venv\Scripts\activate
3. Install Dependencies
bash
pip install -r requirements.txt
4. Configure Environment Variables
bash
cp .env.example .env
# Edit .env with your credentials
nano .env
5. Run Migrations
bash
python manage.py makemigrations
python manage.py migrate
6. Create Superuser (Admin)
bash
python manage.py createsuperuser
7. Run Development Server
bash
python manage.py runserver
8. Access the Application
API Base URL: http://localhost:8000/

Admin Panel: http://localhost:8000/admin/

Test Interface: http://localhost:8000/test/

Configuration
Environment Variables (.env)
Create a .env file in the project root with the following variables:

env
# Django Settings
DEBUG=True
SECRET_KEY=your-secret-key-here
ALLOWED_HOSTS=localhost,127.0.0.1

# M-Pesa Daraja API Credentials
MPESA_CONSUMER_KEY=your_consumer_key
MPESA_CONSUMER_SECRET=your_consumer_secret
MPESA_PASSKEY=your_passkey
MPESA_SHORTCODE=174379
MPESA_TILL_NUMBER=your_till_number
MPESA_ENVIRONMENT=sandbox
MPESA_CALLBACK_URL=https://your-domain.com/mpesa/callback/
Production Configuration
For production, update the following:

env
DEBUG=False
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
MPESA_ENVIRONMENT=production
API Endpoints
1. Initiate STK Push
Endpoint: POST /api/stk-push/

Request Body:

json
{
  "phone_number": "254712345678",
  "amount": 100,
  "account_reference": "INV-12345",
  "transaction_desc": "Payment for invoice",
  "metadata": {"customer_id": 123}
}
Response:

json
{
  "success": true,
  "data": {
    "id": 1,
    "checkout_request_id": "ws_CO_123456789",
    "merchant_request_id": "12345-67890",
    "status": "pending",
    "message": "STK Push sent successfully"
  }
}
2. Check Transaction Status
Endpoint: POST /api/check-status/

Request Body:

json
{
  "checkout_request_id": "ws_CO_123456789"
}
Response:

json
{
  "success": true,
  "data": {
    "id": 1,
    "checkout_request_id": "ws_CO_123456789",
    "transaction_id": "NCL123456789",
    "amount": 100,
    "phone_number": "254712345678",
    "status": "success",
    "result_desc": "The service request is processed successfully.",
    "created_at": "2024-01-01T12:00:00Z"
  }
}
3. Get All Transactions
Endpoint: GET /api/transactions/

Query Parameters (optional):

status - Filter by status (pending, success, failed, cancelled, timeout)

limit - Number of records to return (default: 100)

offset - Number of records to skip (default: 0)

Response:

json
{
  "success": true,
  "data": {
    "count": 10,
    "transactions": [...]
  }
}
4. Get Transaction by Reference
Endpoint: GET /api/transaction/{account_reference}/

Response:

json
{
  "success": true,
  "data": {
    "id": 1,
    "phone_number": "254712345678",
    "amount": 100,
    "account_reference": "INV-12345",
    "status": "success"
  }
}
Testing
Using the Test Interface
Access the test interface at: http://localhost:8000/test/

The test interface provides:

Initiate STK Push - Form to send payment requests

Check Status - Query transaction status

Search Transactions - Find by account reference

All Transactions - List all transactions

API Documentation - Complete API reference

Testing with cURL
Initiate STK Push:

bash
curl -X POST http://localhost:8000/api/stk-push/ \
  -H "Content-Type: application/json" \
  -d '{
    "phone_number": "254712345678",
    "amount": 100,
    "account_reference": "INV-12345",
    "transaction_desc": "Test payment"
  }'
Check Status:

bash
curl -X POST http://localhost:8000/api/check-status/ \
  -H "Content-Type: application/json" \
  -d '{
    "checkout_request_id": "ws_CO_123456789"
  }'
Get All Transactions:

bash
curl -X GET http://localhost:8000/api/transactions/
Project Structure
text
payafrica/
├── PayAfrica/
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── mpesa/
│   ├── __init__.py
│   ├── admin.py
│   ├── models.py
│   ├── urls.py
│   ├── views.py
│   ├── utils.py
│   └── serializers.py
├── test_mpesa/
│   ├── __init__.py
│   ├── views.py
│   ├── urls.py
│   └── templates/
│       └── test_mpesa/
│           ├── base.html
│           ├── dashboard.html
│           ├── initiate_stk_push.html
│           ├── check_status.html
│           ├── transactions.html
│           ├── search_transaction.html
│           └── api_documentation.html
├── logs/
│   ├── django.log
│   └── mpesa.log
├── requirements.txt
├── .env
├── manage.py
└── README.md
Usage Examples
Python (Requests)
python
import requests

# Initiate STK Push
url = "http://localhost:8000/api/stk-push/"
payload = {
    "phone_number": "254712345678",
    "amount": 100,
    "account_reference": "INV-12345",
    "transaction_desc": "Test payment"
}
response = requests.post(url, json=payload)
print(response.json())

# Check Status
status_url = "http://localhost:8000/api/check-status/"
status_payload = {
    "checkout_request_id": "ws_CO_123456789"
}
status_response = requests.post(status_url, json=status_payload)
print(status_response.json())
JavaScript (Fetch)
javascript
// Initiate STK Push
fetch('/api/stk-push/', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    phone_number: '254712345678',
    amount: 100,
    account_reference: 'INV-12345',
    transaction_desc: 'Test payment'
  })
})
.then(response => response.json())
.then(data => console.log(data));

// Check Status
fetch('/api/check-status/', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    checkout_request_id: 'ws_CO_123456789'
  })
})
.then(response => response.json())
.then(data => console.log(data));
Error Handling
Common Error Codes
Code	Description
400	Bad Request - Invalid input data
401	Unauthorized - Authentication required
404	Not Found - Resource not found
500	Internal Server Error
Error Response Format
json
{
  "success": false,
  "error": "Error message here",
  "response_code": 400
}
Common M-Pesa Errors
Code	Description
1032	Transaction cancelled by user
1037	Transaction timeout
2001	Insufficient funds
2002	Invalid phone number
2003	Invalid amount
Security
CSRF Protection
All POST requests require CSRF token. Include it in your requests:

python
headers = {
    'X-CSRFToken': 'your_csrf_token_here',
    'Content-Type': 'application/json'
}
CORS Configuration
The API supports CORS for cross-origin requests. Configure allowed origins in settings.py:

python
CORS_ALLOWED_ORIGINS = [
    'https://yourdomain.com',
    'https://www.yourdomain.com',
]
SSL/TLS
For production, always use HTTPS. Configure SSL in your web server.

FAQ
Q: What is STK Push?
A: STK (Session Toolkit) Push is Safaricom's USSD-based payment method that sends a push notification to the customer's phone.

Q: Do I need a Daraja API account?
A: Yes, you need to register for Safaricom's Daraja API to get credentials.

Q: Can I use this in sandbox mode?
A: Yes, set MPESA_ENVIRONMENT=sandbox in your .env file.

Q: How do I handle callbacks?
A: The API automatically handles callbacks at /mpesa/callback/. Just set your callback URL in the configuration.

Q: What happens if a payment fails?
A: The transaction status will be updated to 'failed' and you can query the error details.

Q: Can I customize the test interface?
A: Yes, all templates are in test_mpesa/templates/ and can be modified.

Contributing
Fork the repository

Create a feature branch (git checkout -b feature/amazing-feature)

Commit your changes (git commit -m 'Add amazing feature')

Push to the branch (git push origin feature/amazing-feature)

Open a Pull Request

Development Guidelines
Follow PEP 8 style guide

Write tests for new features

Update documentation

Use meaningful commit messages

License
This project is licensed under the MIT License - see the LICENSE file for details.

Support
For support, email: support@payafrica.com

Acknowledgments
Safaricom Daraja API Team

Django Community

All contributors

<p align="center"> <strong>Built with ❤️ by the PayAfrica Team</strong><br> <em>Empowering African Digital Payments</em> </p> ```
