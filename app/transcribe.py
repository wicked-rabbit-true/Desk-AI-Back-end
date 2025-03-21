import io
import os
import base64
import httpx
import json

from flask import jsonify
from app.chat_assistant import ChatAssistant
from utils.format_datetime import current_date_time

# Load environment variables
GROQ_API_KEY = os.getenv('GROQ_API_KEY', '')
BASE_URL = os.getenv('GROQ_BASE_URL', '')

class Transcriber:
    
    def __init__(self):
        
        self.api_key = GROQ_API_KEY
        self.base_url = BASE_URL
        self.current_date = current_date_time()
        self.chat_assistant = ChatAssistant()

    def _make_request(self, url: str, headers: dict, files: dict = None, data: dict = None):
        """Helper function to send HTTP requests with error handling."""
        try:
            with httpx.Client(verify=False, timeout=30) as client:
                response = client.post(url, headers=headers, files=files, data=data)
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as e:
            return {"error": f"API request failed: {str(e)}"}
        except Exception as e:
            return {"error": f"Unexpected error: {str(e)}"}

    def process_audio(self, audio_content: bytes, model: str, language: str = None):
        """Processes audio content using the Groq API."""

        url = f"{self.base_url}/audio/transcriptions"
        headers = {"Authorization": f"Bearer {self.api_key}"}
        
        file = io.BytesIO(audio_content)

        files = {"file": ("audio.mp3", file)}

        data = {"model": model, "response_format": "verbose_json"}

        if language:
            data["language"] = language

        return self._make_request(url, headers, files, data)
    
    def store_transcription(self, filename, transcription):
        # Create a dictionary to store the JSON object data
        data = {
            "filename": filename,
            "transcription": transcription
        }
        # Define the file path
        file_path = f'data/{filename}.json'

        try:
            with open(file_path, 'w') as file:
                json.dump(data, file)

            return file_path
        except Exception as e:
            return {"error": f"Failed to store data: {str(e)}"}

    def translate_audio():
        
        return
    def transcribe_audio(self, request):
        """Handles transcription API endpoint."""

        file = request.files.get('file')
        file_name = file.filename
        
        if not file or file_name == '':
            return jsonify({"error": "No file selected"}), 400
        
        audio_content = file.read()
        language = request.form.get("lang")
        speakers = request.form.get("speakers")
        
        result = self.process_audio(
                audio_content=audio_content,
                model='whisper-large-v3',
                language=language
            )

        if "error" in result:
            return jsonify(result), 500
        
        transcription = result.get("segments", [])
        train_data_path = self.store_transcription(file_name, transcription)
        
        audio_base64 = base64.b64encode(audio_content).decode('utf-8')
        assistant_id = self.chat_assistant._create_assistant(train_data_path)
        thread_id = self.chat_assistant._create_thread()
        
        """Summarize and Extract Key Point from Transcription"""
        
        conversation_text = " ".join([seg["text"] for seg in transcription])
        summarzie = self.chat_assistant.summarize_transcription(conversation_text)
        key_points = self.chat_assistant.extract_key_points(conversation_text)
        
        
        return jsonify({
            "filename": file.filename,
            "audio_data": audio_base64,
            "segments": transcription,
            "dateTime": self.current_date,
            "summarize": summarzie,
            "key_points": key_points,
            "ai_assistant_id": assistant_id,
            "ai_thread_id": thread_id
        })