from datetime import datetime
from app.extensions import db
from passlib.hash import pbkdf2_sha256 as sha256

class UserModel(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    phone_number = db.Column(db.String(20))
    country = db.Column(db.String(20))
    region = db.Column(db.String(20))
    city = db.Column(db.String(20))
    address = db.Column(db.String(255))
    postal_code = db.Column(db.String(20))
    avatar_url = db.Column(db.String(255))
    role = db.Column(db.String(20), default="customer")
    status = db.Column(db.String(20), default="pending")
    verify_code = db.Column(db.String(255), default="")
    email_verify = db.Column(db.Integer, default=0)
    phone_verify = db.Column(db.Integer, default=0)
    token_created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __init__(self, email,        
                 password, 
                 first_name, 
                 last_name, 
                 phone_number="", 
                 country="", 
                 region="", 
                 city="", 
                 address="", 
                 postal_code="", 
                 avatar_url="", 
                 status="pending",
                 verify_code = "",
                 email_verify = 0
        ):

        self.email = email
        self.password_hash = self.generate_hash(password)
        self.first_name = first_name
        self.last_name = last_name
        self.phone_number = phone_number
        self.country = country
        self.region = region
        self.city = city
        self.address = address
        self.avatar_url = avatar_url
        self.postal_code = postal_code
        self.status = status
        self.verify_code = verify_code
        self.email_verify = email_verify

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
            "phone_number": self.phone_number,
            "country": self.country,
            "region": self.region,
            "city": self.city,
            "address": self.address,
            "postal_code": self.postal_code,
            "avatarUrl": self.avatar_url,
            "role": self.role,
            "status": self.status,
            "email_verify": self.email_verify,
            "phone_verify": self.phone_verify
        }