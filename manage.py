from flask import Flask
from flask_cors import CORS
from dotenv import load_dotenv
from app.routes import route_setup
from app.config import config_setup
from app.extensions import third_party_setup, db
load_dotenv(".env")

app = Flask(__name__)
CORS(app, resources={r"/*":{"origins":"*"}})

route_setup(app)
config_setup(app)
third_party_setup(app)

# Create database tables (use Flask-Migrate in production)
# manage.py (once)
with app.app_context():
    db.create_all()


if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5000, debug=True)