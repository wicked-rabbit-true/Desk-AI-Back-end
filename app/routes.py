from routes.transcribe_routes import transcribe_bp
from routes.auth_routes import auth_bp

# Register Blueprints (routers)
def route_setup(app):
    
    app.register_blueprint(transcribe_bp, url_prefix='/api/transcribe')
    app.register_blueprint(auth_bp, url_prefix='/api/auth')