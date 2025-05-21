import os
from openai import OpenAI
from flask import jsonify
import json
from utils.upload import upload_file

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mp3', 'wav', 'm4a', 'ogg', 'webm'}

if OPENAI_API_KEY is None:
    raise ValueError("API key is not set. Please set the OPENAI_API_KEY environment variable.")

class VideoTranscription:
    def __init__(self):
        # Ensure API key is set
        self.client = OpenAI(api_key=OPENAI_API_KEY)

    def transcribe_video(self, request):
        """Transcribes a video using OpenAI's Whisper API."""

        data = request.get_json(silent=True) or {}
        file_name = data.get("file_name")
        changed_file_name = data.get("changed_file_name")
        uploads_dir = os.path.join(os.getcwd(), "uploads/audio_transcription")
        file_path = os.path.join(uploads_dir, changed_file_name)

        return jsonify({ "result", "success"})

    def translate_video(self, video):
        """Translates a video using OpenAI's Whisper API."""
        
    def upload_video(self, request):
        """Uploads a video to the server."""
        file = request.files.get('file')
        if not file:
            return jsonify({"error": "No file provided"}), 400
        
        uploads_dir = os.path.join(os.getcwd(), "uploads/video_transcription")
        if not os.path.exists(uploads_dir):
            os.makedirs(uploads_dir)
        return upload_file(uploads_dir, file, ALLOWED_EXTENSIONS)