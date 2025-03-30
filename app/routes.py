from routes.transcribe_routes import transcribe_bp  # Import Blueprint

# Register Blueprints (routers)
def route_setup(app):
    #Transcription router
    app.register_blueprint(transcribe_bp, url_prefix='/api/transcribe')