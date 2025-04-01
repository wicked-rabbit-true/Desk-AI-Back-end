from flask import Blueprint, request
from flask_jwt_extended import jwt_required
from app.resources.auth import Auth

auth_bp = Blueprint('auth', __name__)
auth_resource = Auth()

@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    return auth_resource.get_current_user(request)

@auth_bp.route('/sign-up', methods=['POST'])
def sign_up():
    return auth_resource.sign_up(request)

@auth_bp.route('/sign-in', methods=['POST'])
def sign_in():
    return auth_resource.sign_in(request)

@auth_bp.route('/update-password', methods=['POST'])
def update_password():
    return auth_resource.update_password(request)
