from twilio.rest import Client
from flask import current_app
import os

def send_whatsapp_verification(phone_number, verification_code):
    """Send verification code via WhatsApp using Twilio."""
    try:
        # Get Twilio credentials from environment variables
        account_sid = os.getenv('TWILIO_ACCOUNT_SID')
        auth_token = os.getenv('TWILIO_AUTH_TOKEN')
        whatsapp_number = os.getenv('TWILIO_WHATSAPP_NUMBER')
        print(account_sid, auth_token, whatsapp_number)

        if not all([account_sid, auth_token, whatsapp_number]):
            print("Missing Twilio credentials")
            return False

        # Initialize Twilio client
        client = Client(account_sid, auth_token)

        # Send WhatsApp message
        client.messages.create(
            from_=f'{whatsapp_number}',
            body=f'Your verification code is: {verification_code}. This code will expire in 10 minutes.',
            to=f'{phone_number}'
        )

        return True
    except Exception as e:
        print(f"Error sending WhatsApp message: {str(e)}")
        return False 