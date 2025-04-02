from flask import jsonify
from flask_jwt_extended import create_access_token, create_refresh_token, get_jwt_identity
from app.models.user import User
from app.extensions import db
from app.services.email_service import generate_verification_code, send_verification_email
from app.services.whatsapp_service import send_whatsapp_verification

class Auth:
    def __init__(self):
        pass

    def sign_up(self, request):
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        first_name = data.get('firstName')
        last_name = data.get('lastName')
        
        if not email or not password:
            return jsonify({"msg": "Email and password are required"}), 400

        if User.query.filter_by(email=email).first():
            return jsonify({"msg": "User already exists"}), 400

        # Generate email verification code
        email_verification_code = generate_verification_code()

        # Create and store the new user
        user = User(
            email=email, 
            password=password, 
            first_name=first_name, 
            last_name=last_name,
            verify_code=email_verification_code
        )

        db.session.add(user)
        db.session.commit()
        
        # Send verification email
        if not send_verification_email(email, email_verification_code):
            return jsonify({"msg": "Failed to send verification email"}), 500

        # Generate a JWT token using the email as identity
        access_token = create_access_token(identity=email)
        refresh_token = create_refresh_token(identity=email)

        return jsonify({
            "accessToken": access_token, 
            "refreshToken": refresh_token,  
            "user": user.to_dict(),
        }), 201

    def verify_email(self, request):
        data = request.get_json()
        email = data.get('email')
        code = data.get('code')
        print(email, code)
        if not email or not code:
            return jsonify({"msg": "Email and verification code are required"}), 400

        user = User.query.filter_by(email=email).first()
        if not user:
            return jsonify({"msg": "User not found"}), 404

        if user.verify_code != code:
            return jsonify({"msg": "Invalid verification code"}), 400

        # Update user verification status
        user.email_verify = 1
        user.verify_code = None
        db.session.commit()

        return jsonify({"msg": "Email verified successfully"}), 200

    def verify_whatsapp(self, request):
        data = request.get_json()
        email = get_jwt_identity()
        phone_code = data.get('code')
        
        if not phone_code:
            return jsonify({"msg": "Verification code are required"}), 400

        user = User.query.filter_by(email=email).first()
        if not user:
            return jsonify({"msg": "User not found"}), 404

        if user.verify_code != phone_code:
            return jsonify({"msg": "Invalid verification code"}), 400

        # Update user WhatsApp verification status
        user.phone_verify = 1
        user.verify_code = None
        db.session.commit()

        return jsonify({"msg": "WhatsApp verified successfully"}), 200

    def request_phone_code(self, request):
        data = request.get_json()
        email = get_jwt_identity()
        phone_number = data.get('phone_number')

        if not phone_number:
            return jsonify({"msg": "Phone number is required"}), 400    
        
        user = User.query.filter_by(email=email).first()
        if not user:
            return jsonify({"msg": "User not found"}), 404
        
        verification_code = generate_verification_code()
        print(verification_code)
        user.verify_code = verification_code
        db.session.commit()

        if not send_whatsapp_verification(phone_number, verification_code):
            return jsonify({"msg": "Failed to send WhatsApp verification"}), 500

        return jsonify({"msg": "Phone code sent successfully"}), 200

    def resend_verification(self, request):
        data = request.get_json()
        email = data.get('email') or get_jwt_identity()
        phone_number = data.get('phone_number')
        verification_type = data.get('type', 'email')
        
        if not email:
            return jsonify({"msg": "Email is required"}), 400

        user = User.query.filter_by(email=email).first()

        if not user:
            return jsonify({"msg": "User not found"}), 404
        
        verification_code = generate_verification_code()
        user.verify_code = verification_code
        
        if verification_type == 'email':
            
            if not send_verification_email(email, verification_code):
                return jsonify({"msg": "Failed to send code to email"}), 500
            msg = "Email verification code resent successfully"

        elif verification_type == 'whatsapp':

            if not phone_number:
                return jsonify({"msg": "Phone number is required"}), 400

            if not send_whatsapp_verification(phone_number, verification_code):
                return jsonify({"msg": "Failed to send code to Phone"}), 500
            msg = "WhatsApp verification code resent successfully"

        else:
            return jsonify({"msg": "Invalid verification type"}), 400

        db.session.commit()
        return jsonify({"msg": msg}), 200

    def sign_in(self, request):
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        
        if not email or not password:
            return jsonify({
                "msg": "Email and password are required",
                "status": 0,
                "code": "MISSING_CREDENTIALS"
            }), 400

        user = User.query.filter_by(email=email).first()
        
        if not user:
            return jsonify({
                "msg": "User not found",
                "status": 0,
                "code": "USER_NOT_FOUND"
            }), 404

        if not user.check_password(password):
            return jsonify({
                "msg": "Invalid credentials",
                "status": 0,
                "code": "INVALID_CREDENTIALS"
            }), 401

        # Generate tokens
        access_token = create_access_token(identity=email)
        refresh_token = create_refresh_token(identity=email)
        user_data = user.to_dict()
    
        if not user.email_verify:
            return jsonify({
                "msg": "Please verify your email first",
                "status": 0,
                "code": "EMAIL_VERIFICATION_REQUIRED",
                "email_verify": False,
                "accessToken": access_token,
                "refreshToken": refresh_token,
                "user": user_data
            }), 200
        
        elif not user.phone_verify:
            return jsonify({
                "msg": "Please verify your phone number first",
                "status": 0,
                "code": "PHONE_VERIFICATION_REQUIRED",
                "phone_verify": False,
                "accessToken": access_token,
                "refreshToken": refresh_token,
                "user": user_data
            }), 200

        return jsonify({
            "msg": "Sign in successful",
            "status": 1,
            "code": "SUCCESS",
            "accessToken": access_token,
            "refreshToken": refresh_token,
            "user": user_data
        }), 200

    def reset_password(self, request):
        data = request.get_json()
        email = data.get('email')
        verification_type = data.get('type', 'email')  # 'email' or 'whatsapp'
        
        if not email:
            return jsonify({"msg": "Email is required"}), 400
        
        user = User.query.filter_by(email=email).first()
        if not user:
            return jsonify({"msg": "User not found"}), 404
        
        # Generate reset code
        reset_code = generate_verification_code()

        if verification_type == 'email':
            user.verify_code = reset_code
            if not send_verification_email(email, reset_code):
                return jsonify({"msg": "Failed to send reset code"}), 500
            msg = "Reset code sent to your email"
        elif verification_type == 'whatsapp':
            if not user.phone_number:
                return jsonify({"msg": "No WhatsApp number registered"}), 400
            user.verify_code = reset_code
            if not send_whatsapp_verification(user.phone_number, reset_code):
                return jsonify({"msg": "Failed to send WhatsApp reset code"}), 500
            msg = "Reset code sent to your WhatsApp"
        else:
            return jsonify({"msg": "Invalid verification type"}), 400

        db.session.commit()
        return jsonify({"msg": msg}), 200

    def update_password(self, request):
        data = request.get_json()
        email = data.get('email')
        code = data.get('code')
        new_password = data.get('new_password')
        verification_type = data.get('type', 'email')  # 'email' or 'whatsapp'
        
        if not email or not code or not new_password:
            return jsonify({"msg": "Email, code and new password are required"}), 400
        
        user = User.query.filter_by(email=email).first()
        if not user:
            return jsonify({"msg": "User not found"}), 404

        # Check verification code based on type
        if verification_type == 'email':
            if user.verify_code != code:
                return jsonify({"msg": "Invalid reset code"}), 400
            user.verify_code = None
        elif verification_type == 'whatsapp':
            if not user.phone_number:
                return jsonify({"msg": "No WhatsApp number registered"}), 400
            if user.verify_code != code:
                return jsonify({"msg": "Invalid reset code"}), 400
            user.verify_code = None
        else:
            return jsonify({"msg": "Invalid verification type"}), 400

        # Update password
        user.password_hash = user.generate_hash(new_password)
        db.session.commit()

        return jsonify({"msg": "Password updated successfully"}), 200
    
    def get_current_user(self, request):
        email = get_jwt_identity()
        user = User.query.filter_by(email=email).first()
        if not user:
            return jsonify({"msg": "User not found"}), 404
        return jsonify({"user": user.to_dict()}), 200