import jwt
import os

# Get JWT secret key from environment or use a default value
JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'desk-ai-1999-08-29')

def generate_token_with_expiration(email):
    return jwt.encode({'email': email}, JWT_SECRET_KEY, algorithm='HS256')

def validate_token(token):
    try:
        return jwt.decode(token, JWT_SECRET_KEY, algorithms="HS256")
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None
