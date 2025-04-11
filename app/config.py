import os

def config_setup(app):
    app.config['BASIC_AUTH_USERNAME'] = 'admin'
    app.config['BASIC_AUTH_PASSWORD'] = 'admin'
    
    # Updated PostgreSQL configuration for online database
    app.config['SQLALCHEMY_DATABASE_URI'] = (
        'postgresql://doadmin:AVNS_yuvoydrqUvcHX0b0N8s@'
        'db-postgresql-nyc1-28725-do-user-20317034-0.m.db.ondigitalocean.com:25061/'
        'desk-ai-pool?sslmode=require'
    )
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['JWT_SECRET_KEY'] = os.getenv("JWT_SECRET_KEY", "desk-ai-0829!!!")  # Change this for production!
