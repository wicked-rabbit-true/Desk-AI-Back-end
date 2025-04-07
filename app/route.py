from app.routes.transcribe_routes import transcribe_bp
from app.routes.auth_routes import auth_bp
from app.routes.ocr_routes import ocr_bp

def route_setup(app):
    
    app.register_blueprint(transcribe_bp, url_prefix='/api/transcribe')
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(ocr_bp, url_prefix='/api/ocr')