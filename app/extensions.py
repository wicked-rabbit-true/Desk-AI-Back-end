from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_mail import Mail

# Create extension instances (they will be initialized later with the app)
db = SQLAlchemy()
jwt = JWTManager()

def third_party_setup(app):
    # Initialize SQLAlchemy and JWTManager with the app
    jwt.init_app(app)
    db.init_app(app)
