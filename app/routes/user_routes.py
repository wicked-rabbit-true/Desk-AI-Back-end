from flask import Blueprint, request, send_from_directory
from app.resources.user import User
from flask_jwt_extended import jwt_required

user_bp = Blueprint('user', __name__)
user = User()

@user_bp.route('/create', methods=['POST'])
@jwt_required()
def create():
    return user.create(request)

@user_bp.route('/update', methods=['POST'])
@jwt_required()
def update():
    return user.update(request)

@user_bp.route('/list', methods=['GET'])
@jwt_required()
def list():
    return user.list(request)

@user_bp.route('/get/<id>', methods=['GET'])
@jwt_required()
def get(id):
    return user.get(id)

@user_bp.route('/change-password', methods=['POST'])
@jwt_required()
def change_password():
    return user.change_password(request)

@user_bp.route('/delete/<id>', methods=['DELETE'])
@jwt_required()
def delete(id):
    return user.delete(id)

@user_bp.route('/avatar/uploads/users/<path:filename>', methods=['GET'])
def get_avatar(filename):
    return send_from_directory("uploads/users/", filename)