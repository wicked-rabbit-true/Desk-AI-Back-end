from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
db = SQLAlchemy()
jwt = JWTManager()

def third_party_setup(app):
    jwt.init_app(app)
    db.init_app(app)
