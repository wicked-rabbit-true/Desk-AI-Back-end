from flask import jsonify
from flask_jwt_extended import create_access_token, create_refresh_token, get_jwt_identity
from app.services.email_service import generate_verification_code, send_verification_email, send_reset_email
from app.models.user import UserModel
from app.extensions import db
from datetime import timedelta, datetime
from app.services.token_service import validate_token
import os

TOKEN_EXPIRATION_TIME = os.getenv('TOKEN_EXPIRATION_TIME', 10)

class Auth:
    
    def __init__(self):
        pass

    def sign_in(self, request):
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        
        if not email or not password:
            return jsonify({
                "message": "Email and password are required",
                "status": 0,
            }), 400

        user = UserModel.query.filter_by(email=email).first()
        
        if not user:
            return jsonify({
                "message": "User not found",
                "status": 0,
            }), 404

        if not user.check_password(password):
            return jsonify({
                "message": "Invalid credentials",
                "status": 0,
            }), 401

        # Generate tokens
        access_token = create_access_token(identity=email, expires_delta=timedelta(days=1))
        refresh_token = create_refresh_token(identity=email, expires_delta=timedelta(days=30))
        user_data = user.to_dict()
    
        # if not user.email_verify or user.email_verify == 0:
        #     return jsonify({
        #         "message": "Please verify your email first",
        #         "status": 0,
        #         "email_verify": False,
        #     }), 400

        return jsonify({
            "message": "Sign in successful",
            "status": 1,
            "accessToken": access_token,
            "refreshToken": refresh_token,
            "user": user_data
        }), 200
    
    def sign_up(self, request):

        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        first_name = data.get('firstName')
        last_name = data.get('lastName')
        
        if not email or not password:
            return jsonify({"msg": "Email and password are required", "status": 0}), 400

        if UserModel.query.filter_by(email=email).first():
            return jsonify({"msg": "User already exists", "status": 0}), 400

        # Generate email verification code
        email_verification_code = generate_verification_code()

        # Create and store the new user
        user = UserModel(
            email=email, 
            password=password, 
            first_name=first_name, 
            last_name=last_name,
            verify_code=email_verification_code,
        )
        
        # Send verification email
        # if not send_verification_email(email, email_verification_code):
        #     return jsonify({"msg": "Failed to send verification email", "status": 0}), 500

        db.session.add(user)
        db.session.commit()

        return jsonify({ "status": 1 }), 201
    
    def verify_email(self, request):
        data = request.get_json()
        code = data.get('code')
        token = data.get('token')
        
        if not code or not token:
            return jsonify({"msg": "Verification code and token are required"}), 400

        token_data = validate_token(token)

        if not token_data:
            return jsonify({"msg": "Invalid token"}), 400

        email = token_data.get('email')
        user = UserModel.query.filter_by(email=email).first()

        if not user:
            return jsonify({"msg": "Invalid token"}), 400

        if user.token_created_at < datetime.utcnow() - timedelta(minutes=int(TOKEN_EXPIRATION_TIME)):
            return jsonify({"msg": "Verification code expired"}), 400

        if user.verify_code != code:
            return jsonify({"msg": "Invalid verification code"}), 400

        user.email_verify = 1
        user.status = "active"
        user.verify_code = None
        db.session.commit()

        return jsonify({"msg": "Email verified successfully"}), 200
    
    def resend_verification(self, request):
        
        data = request.get_json()
        token = data.get('token')
        provider = data.get('provider')

        if not token:
            return jsonify({"msg": "Token is required"}), 400

        token_data = validate_token(token)
        email = token_data.get('email')

        user = UserModel.query.filter_by(email=email).first()

        if not user:
            return jsonify({"msg": "User not found"}), 404
        
        verification_code = generate_verification_code()
        user.verify_code = verification_code
        user.token_created_at = datetime.utcnow()

        if provider == "email_verify":
            if not send_verification_email(email, verification_code):
                return jsonify({"msg": "Failed to send code to email"}), 500
            msg = "Email verification code resent successfully"
        else:
            if not send_reset_email(email, verification_code):
                return jsonify({"msg": "Failed to send code to email"}), 500
            msg = "Reset code sent to email"

        db.session.commit()
        return jsonify({"msg": msg}), 200
    
    def reset_password(self, request):
        data = request.get_json()
        email = data.get('email')

        if not email:
            return jsonify({"msg": "Email is required"}), 400
        
        user = UserModel.query.filter_by(email=email).first()
        if not user:
            return jsonify({"msg": "User not found"}), 404  
        
        reset_code = generate_verification_code()
        user.verify_code = reset_code
        user.token_created_at = datetime.utcnow()
        db.session.commit()

        if not send_reset_email(email, reset_code):
            return jsonify({"msg": "Failed to send reset code"}), 500
        
        return jsonify({"msg": "Reset code sent to email"}), 200

    def update_password(self, request):

        data = request.get_json()
        token = data.get('token')
        code = data.get('code')
        new_password = data.get('new_password')
        
        if not code or not new_password:
            return jsonify({"msg": "Code and new password are required"}), 400
        
        token_data = validate_token(token)

        if not token_data:
            return jsonify({"msg": "Invalid token"}), 400
        
        email = token_data.get('email')
        user = UserModel.query.filter_by(email=email).first()
        
        if user.token_created_at < datetime.utcnow() - timedelta(minutes=int(TOKEN_EXPIRATION_TIME)):
            return jsonify({"msg": "Verification code expired"}), 400
        
        if user.check_password(new_password):
            return jsonify({"msg": "New password cannot be the same as the old password"}), 400
        
        if user.verify_code != code:
            return jsonify({"msg": "Invalid reset code"}), 400

        user.password_hash = user.generate_hash(new_password)
        db.session.commit()

        return jsonify({"msg": "Password updated successfully"}), 200
    
    def get_current_user(self, request):
        email = get_jwt_identity()
        user = UserModel.query.filter_by(email=email).first()
        if not user:
            return jsonify({"msg": "User not found"}), 404
        return jsonify({"user": user.to_dict()}), 200