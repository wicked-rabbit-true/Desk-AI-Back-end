from flask import Flask
from flask_cors import CORS
from .extensions import db, third_party_setup
from .config import config_setup
from .route import route_setup
from .socket_handlers import socketio

def create_app():
    app = Flask(__name__)
    CORS(app, resources={r"/*": {"origins": "*"}})

    socketio.init_app(app)

    # Set up routes and configurations
    route_setup(app)
    config_setup(app)
    third_party_setup(app)
    
    with app.app_context():
        #db.drop_all()
        db.create_all()
    
    return app 