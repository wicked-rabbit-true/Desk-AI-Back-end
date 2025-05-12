import uuid
from flask import jsonify
from app.models.user import UserModel
from app.extensions import db
from flask_jwt_extended import get_jwt_identity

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
        phone_number = request.form.get('phone_number')
        country = request.form.get('country')
        region = request.form.get('region')
        city = request.form.get('city')
        address = request.form.get('address')
        postal_code = request.form.get('postal_code')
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

        user_id = request.form.get('user_id')
        user = UserModel.query.filter_by(id=user_id).first()
        print(user)
        email = request.form.get('email')
        avatar = request.files.get('avatarUrl')

        if avatar:
            file_extension = avatar.filename.rsplit('.', 1)[1].lower()
            uu_id = uuid.uuid4().hex
            new_file_name = f"{uu_id}.{file_extension}"
            avatar_url = f"uploads/users/{new_file_name}"
            avatar.save(avatar_url)
        else:
            avatar_url = None

        existing_user = UserModel.query.filter(UserModel.id != user_id, UserModel.email == email).first()
        if existing_user:
            
            return jsonify({"msg": "Email already exists", "status": 0}), 400
        
        user.first_name = request.form.get('firstName') or user.first_name
        user.last_name =  request.form.get('lastName') or user.last_name
        user.email = request.form.get('email') or user.email
        user.phone_number = request.form.get('phone_number') or user.phone_number
        user.country = request.form.get('country') or user.country
        user.region = request.form.get('region') or user.region
        user.city = request.form.get('city') or user.city
        user.address = request.form.get('address') or user.address
        user.postal_code = request.form.get('postal_code') or user.postal_code
        user.status = request.form.get('status') or user.status
        user.email_verify = request.form.get('email_verify') or user.email_verify

        if avatar:
            user.avatar_url = avatar_url

        db.session.commit()

        return jsonify({"msg": "User updated", "status": 1}), 200
    
    def list(self, request):
        
        users = UserModel.query.filter(UserModel.role!="admin").order_by(UserModel.created_at.desc()).all()
        users_list = [user.to_dict() for user in users]
        return jsonify({"users": users_list}), 200
    
    def get(self, id):
        user = UserModel.query.get(id)
        return jsonify({"user": user.to_dict()}), 200
    
    def delete(self, id):
        user = UserModel.query.get(id)
        db.session.delete(user)
        db.session.commit()
        return jsonify({"msg": "User deleted", "status": 1}), 200

    def change_password(self, request):
        
        data = request.get_json(silent=True) or {}
        email = get_jwt_identity()
        user = UserModel.query.filter_by(email=email).first()
        old_password = data.get("oldPassword")
        new_password = data.get("newPassword")

        if not old_password or not new_password:
            return jsonify({"msg": "Old password and new password are required"}), 400
        
        if not user.check_password(old_password):
            return jsonify({"msg": "Old password is incorrect"}), 400

        if new_password == old_password:
            return jsonify({"msg": "New password cannot be the same as the old password"}), 400
        
        user.password = new_password
        db.session.commit()
        
        return jsonify({"msg": "Password changed", "status": 1}), 200
