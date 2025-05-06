from flask import Blueprint, request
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

