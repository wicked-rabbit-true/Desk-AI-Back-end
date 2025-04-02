import os
import random
import string
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

mail = Mail()

def generate_verification_code():
    """Generate a 6-digit verification code."""
    return ''.join(random.choices(string.digits, k=6))

def send_verification_email(user_email, verification_code):
    """Send verification code to user's email."""
    print(os.environ.get('SENDGRID_API_KEY'))
    try:
        html = f'''
            <h1>Email Verification</h1>
            <p>Your verification code is: <strong>{verification_code}</strong></p>
            <p>This code will expire in 10 minutes.</p>
            <p>If you did not request this code, please ignore this email.</p>
        '''
        message = Mail(
            from_email='dev.grisel.tech1025@gmail.com',
            to_emails= user_email,
            subject='Email Verification Code',
            html_content=html)
        sg = SendGridAPIClient(os.environ.get('SENDGRID_API_KEY'))
        sg.send(message)
        return True
    except Exception as e:
        print(f"Error sending email: {str(e)}")
        return False 