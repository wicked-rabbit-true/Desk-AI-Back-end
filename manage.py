from dotenv import load_dotenv
load_dotenv(".env")  # Load the .env file immediately

import os
print("Current working directory:", os.getcwd())
print("GROQ_BASE_URL:", os.getenv("GROQ_BASE_URL"))

from flask import Flask
from flask_cors import CORS
from routes.transcribe_routes import transcribe_bp  # Import Blueprint

app = Flask(__name__)
CORS(app)

# Register Blueprints (routers)
app.register_blueprint(transcribe_bp, url_prefix='/api/transcribe')

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5000, debug=False)
