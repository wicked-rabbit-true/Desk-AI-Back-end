import io
import os
import json
import httpx
from flask import request, jsonify
from app.models.user import UserModel
from app.extensions import db
import uuid

class User:
    def create(self, request):

        avatar = request.files.get('avatarUrl')

        if avatar:
            file_extension = avatar.filename.rsplit('.', 1)[1].lower()
            uu_id = uuid.uuid4().hex
            new_file_name = f"{uu_id}.{file_extension}"
            avatar_url = f"uploads/users/{new_file_name}"
            avatar.save(avatar_url)
        else:
            avatar_url = None

        first_name = request.form.get('firstName')
        last_name = request.form.get('lastName')
        email = request.form.get('email')
        phone_number = request.form.get('phoneNumber')
        country = request.form.get('country')
        region = request.form.get('region')
        city = request.form.get('city')
        address = request.form.get('address')
        postal_code = request.form.get('zipCode')
        status = request.form.get('status')
        email_verify = request.form.get('email_verify')
        
        user = UserModel(
                        email=email,
                        password="rootroot123",
                        first_name=first_name,
                        last_name=last_name,
                        phone_number=phone_number,
                        address=address,
                        city=city,
                        country=country,
                        postal_code=postal_code,
                        region=region,
                        status=status,
                        avatar_url=avatar_url,
                        email_verify=email_verify
                )
        
        db.session.add(user)
        db.session.commit()

        return jsonify({"msg": "User created", "status": 1}), 200

    def update(self, request):
        return "User updated"
    
    def list(self, request):
        return "User list"
    
    def get(self, request):
        return "User get"
    
    def delete(self, request):
        return "User deleted"