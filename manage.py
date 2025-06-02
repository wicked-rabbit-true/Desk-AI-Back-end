import os
from flask import Flask
from flask_cors import CORS
from dotenv import load_dotenv
from app.route import route_setup
from app.config import config_setup
from app.extensions import third_party_setup, db

load_dotenv()

def create_app():
    app = Flask(__name__)
    CORS(app, resources={r"/*":{"origins":"*"}})

    route_setup(app)
    config_setup(app)
    third_party_setup(app)
    
    # Create database tables (use Flask-Migrate in production)
    with app.app_context():
        #db.drop_all()
        db.create_all()
    
    return app

app = create_app()

if __name__ == '__main__':
    # Use a specific port and host to avoid socket issues
    host = os.getenv('SERVER_HOST', '127.0.0.1')
    port = int(os.getenv('SERVER_PORT', 8000))
    
    # Use threaded=True and use_reloader=False for better Windows compatibility
    app.run(host=host, port=port, debug=True, threaded=True, use_reloader=False)