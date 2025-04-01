import os

def config_setup(app):
    app.config['BASIC_AUTH_USERNAME'] = 'admin'
    app.config['BASIC_AUTH_PASSWORD'] = 'admin'
    # PostgreSQL configuration
    # Replace 'username', 'password', 'localhost', and 'dbname' with your actual PostgreSQL credentials.
    app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://postgres:rootroot@localhost:5432/desk-ai-db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['JWT_SECRET_KEY'] = os.getenv("JWT_SECRET_KEY", "desk-ai-secret-key")  # Change this for production!
    
