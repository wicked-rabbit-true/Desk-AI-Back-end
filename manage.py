from flask import Flask
from flask_cors import CORS
from dotenv import load_dotenv
from app.routes import route_setup
from app.config import config_setup

load_dotenv(".env")  # Load the .env file immediately

app = Flask(__name__)
CORS(app, resources={r"/*":{"origins":"*"}})

route_setup(app)
config_setup(app)

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5000, debug=False)