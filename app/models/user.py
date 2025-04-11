from datetime import datetime
from app.extensions import db
from passlib.hash import pbkdf2_sha256 as sha256

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    phone_number = db.Column(db.String(20))
    status = db.Column(db.Integer, default=0)
    role = db.Column(db.String(20), default=1)
    verify_code = db.Column(db.String(255))
    email_verify = db.Column(db.Integer, default=0)
    phone_verify = db.Column(db.Integer, default=0)
    token_created_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __init__(self, email, password, first_name, last_name, verify_code, token_created_at):
        self.email = email
        self.password_hash = self.generate_hash(password)
        self.first_name = first_name
        self.last_name = last_name
        self.verify_code = verify_code
        self.token_created_at = token_created_at
    @staticmethod
    def generate_hash(password):
        return sha256.hash(password)
        
    def check_password(self, password):
        return sha256.verify(password, self.password_hash)
    
    def to_dict(self):
        return {
            "id": self.id,
            "email": self.email,
            "firstName": self.first_name,
            "lastName": self.last_name,
            "createdAt": self.created_at.isoformat(),
            "updatedAt": self.updated_at.isoformat()
        }