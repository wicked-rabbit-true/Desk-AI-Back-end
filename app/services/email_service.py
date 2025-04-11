import os
import random
import string
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail
from app.services.token_service import generate_token_with_expiration

# Get token expiration time from environment or use default of 10 minutes
TOKEN_EXPIRATION_TIME = int(os.environ.get('TOKEN_EXPIRATION_TIME', 10))

def generate_verification_code():
    """Generate a 6-digit verification code."""
    return ''.join(random.choices(string.digits, k=6))

def send_verification_email(user_email, verification_code):
    """Send verification code to user's email."""
    try:
        token = generate_token_with_expiration(user_email)

        html = f'''
            <h1>Email Verification</h1>
            <p>Click the link below to verify your email:</p>
            <p><a href="http://maariv.uk/auth/verify-email?token={token}">Verify Email</a></p>
            <p>Please use this verification code: <strong>{verification_code}</strong></p>
            <p>This verification will expire in {TOKEN_EXPIRATION_TIME} minutes.</p>
            <p>If you did not request this verification, please ignore this email.</p>
        '''
        message = Mail(
            from_email='dev.grisel.tech1025@gmail.com',
            to_emails=user_email,
            subject='Desk AI - Email Verification',
            html_content=html
        )

        # Ensure the API key is set
        api_key = os.environ.get('SENDGRID_API_KEY')
        if not api_key:
            print("Error: SENDGRID_API_KEY environment variable is not set.")
            return False

        sg = SendGridAPIClient(api_key)

        response = sg.send(message)
        
        # Check response status
        if response.status_code == 202:
            print("Email sent successfully!")
            return True
        else:
            print(f"Failed to send email. Status code: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"Error sending email: {str(e)}")
        return False

def send_reset_email(user_email, reset_code):
    """Send reset code to user's email."""
    try:
        token = generate_token_with_expiration(user_email)

        html = f'''
            <h1>Password Reset</h1>
            <p>Click the link below to reset your password:</p>
            <p><a href="http://maariv.uk/auth/update-password?token={token}">Reset Password</a></p>
            <p>Please use this reset code: <strong>{reset_code}</strong></p>
        '''

        message = Mail(
            from_email='dev.grisel.tech1025@gmail.com',
            to_emails=user_email,
            subject='Desk AI - Password Reset',
            html_content=html
        )

        # Ensure the API key is set
        api_key = os.environ.get('SENDGRID_API_KEY')
        if not api_key:
            print("Error: SENDGRID_API_KEY environment variable is not set.")
            return False

        sg = SendGridAPIClient(api_key)

        response = sg.send(message)

        if response.status_code == 202:
            print("Email sent successfully!")
            return True
        else:
            print(f"Failed to send email. Status code: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"Error sending email: {str(e)}")
