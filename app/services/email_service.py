import os
import random
import string
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

def generate_verification_code():
    """Generate a 6-digit verification code."""
    return ''.join(random.choices(string.digits, k=6))

def send_verification_email(user_email, verification_code):
    """Send verification code to user's email."""
    try:
        html = f'''
            <h1>Email Verification</h1>
            <p>Your verification code is: <strong>{verification_code}</strong></p>
            <p>This code will expire in 10 minutes.</p>
            <p>If you did not request this code, please ignore this email.</p>
        '''
        message = Mail(
            from_email='dev.grisel.tech1025@gmail.com',
            to_emails=user_email,
            subject='Email Verification Code',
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
