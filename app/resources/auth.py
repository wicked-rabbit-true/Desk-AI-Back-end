from flask import jsonify
from flask_jwt_extended import create_access_token, create_refresh_token, get_jwt_identity
from werkzeug.security import generate_password_hash
from app.models.user import User
from app.extensions import db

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

        # Create and store the new user
        user = User(email=email, password=password, first_name=first_name, last_name=last_name)
        db.session.add(user)
        db.session.commit()
        
        # Generate a JWT token using the email as identity
        access_token = create_access_token(identity=email)
        refresh_token = create_refresh_token(identity=email)

        return jsonify({"accessToken": access_token, "refreshToken": refresh_token,  "user": user.to_dict()}), 201

    def sign_in(self, request):
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        
        if not email or not password:
            return jsonify({"msg": "Email and password are required"}), 400

        user = User.query.filter_by(email=email).first()
        if not user:
            return jsonify({"msg": "User not found"}), 404

        if not user.check_password(password):
            return jsonify({"msg": "Invalid credentials"}), 401

        access_token = create_access_token(identity=email)
        return jsonify({"accessToken": access_token, "user": user.to_dict()}), 200

    def update_password(self, request):
        data = request.get_json()
        current_password = data.get('current_password')
        new_password = data.get('new_password')
        
        if not current_password or not new_password:
            return jsonify({"msg": "Both current and new passwords are required"}), 400
        
        # Get the current user's identity from the JWT token
        email = get_jwt_identity()
        user = User.query.filter_by(email=email).first()
        if not user:
            return jsonify({"msg": "User not found"}), 404

        if not user.check_password(current_password):
            return jsonify({"msg": "Current password is incorrect"}), 401

        # Update the password (store the hashed new password)
        user.password_hash = generate_password_hash(new_password)
        db.session.commit()
        return jsonify({"msg": "Password updated successfully"}), 200
    
    def get_current_user(self, request):
        email = get_jwt_identity()
        user = User.query.filter_by(email=email).first()
        if not user:
            return jsonify({"msg": "User not found"}), 404
        return jsonify({"user": user.to_dict()}), 200
    
    def generate_email_verification_code():
        
        return