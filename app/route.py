from app.routes.transcribe_routes import transcribe_bp
from app.routes.auth_routes import auth_bp
from app.routes.ocr_routes import ocr_bp
from app.routes.google_ocr_routes import google_ocr_bp
from app.routes.user_routes import user_bp
from app.routes.video_transcription_routes import video_transcription_bp

def route_setup(app):
    
    app.register_blueprint(transcribe_bp, url_prefix='/api/transcribe')
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(ocr_bp, url_prefix='/api/ocr')
    app.register_blueprint(google_ocr_bp, url_prefix='/api/google_ocr')
    app.register_blueprint(user_bp, url_prefix='/api/user')
    app.register_blueprint(video_transcription_bp, url_prefix='/api/video_transcription')