import io
import os
import json
import httpx
import ast
import uuid
import random
from flask import request, jsonify, send_file, after_this_request
from utils.download_best import Download
from app.resources.chat_assistant import ChatAssistant
from utils.format_datetime import current_date_time
from concurrent.futures import ThreadPoolExecutor
from utils.upload import upload_file

# Load environment variables
GROQ_API_KEY = os.getenv('GROQ_API_KEY', '')
GROQ_BASE_URL = os.getenv('GROQ_BASE_URL', '')
ALLOWED_EXTENSIONS = {'mp3', 'mp4', 'avi', 'pdf', 'jpg', 'jpeg', 'png', 'gif', 'bmp', 'tiff', 'ico'}

class Transcriber:
    
    def __init__(self):
        self.api_key = GROQ_API_KEY
        self.groq_base_url = GROQ_BASE_URL
        self.current_date = current_date_time()
        self.chat_assistant = ChatAssistant()
        self.http_client = httpx.Client(verify=False, timeout=30)
        self.executor = ThreadPoolExecutor(max_workers=3)
        self.translation_executor = ThreadPoolExecutor(max_workers=5)

    def process_audio(self, audio_content: bytes, model: str, language: str = None):
        """Processes audio content using the Groq API."""
        
        url = f"{self.groq_base_url}/audio/transcriptions"
        headers = {"Authorization": f"Bearer {self.api_key}"}
        file_obj = io.BytesIO(audio_content)
        files = {"file": ("audio.mp3", file_obj)}
        data = {"model": model, "response_format": "verbose_json"}
        
        if language:
            data["language"] = language
        
        try:
            response = self.http_client.post(url, headers=headers, files=files, data=data)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            return {"error": f"API request failed: {str(e)}"}
        except Exception as e:
            return {"error": f"Unexpected error: {str(e)}"}

    def store_transcription(self, uu_id, filename, transcription):
        """Stores the transcription JSON to a file using UTF-8 encoding."""
        
        data = {"uu_id":uu_id, "filename": filename, "transcription": transcription}
        file_path = f"data/{uu_id}.json"
        
        try:
            with open(file_path, 'w', encoding='utf-8') as file:
                json.dump(data, file, ensure_ascii=False, indent=2)
            return file_path
        except Exception as e:
            return {"error": f"Failed to store data: {str(e)}"}

    def import_file(self):
        try:
            file_url = request.json.get('file_url')
            if not file_url:
                return jsonify({"error": "No file URL provided"}), 400

            download_instance = Download()
            downloaded_file = download_instance.download_from_url(file_url)

            if not downloaded_file or not os.path.exists(downloaded_file):
                return jsonify({"error": "Failed to import the file"}), 500

            # Make sure file is fully closed before deletion
            response = send_file(downloaded_file, as_attachment=True)
            print("downloaded file", response)

            # @after_this_request
            # def remove_file(response):
            #     try:
            #         if os.path.exists(downloaded_file):
            #             os.remove(downloaded_file)
            #             print(f"Deleted file: {downloaded_file}")
            #     except Exception as e:
            #         print(f"Error deleting file: {e}")
            #     return response

            return response  # Send the file

        except Exception as e:
            return jsonify({"error": f"Failed to import file: {str(e)}"}), 500

    def translate_text_groq(self, transcription, target_language):
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        if not isinstance(transcription, str):
            transcription_str = json.dumps(transcription, ensure_ascii=False)
        else:
            transcription_str = transcription

        payload = {
            "model": "llama3-70b-8192",
            "messages": [
                {
                    "role": "system",
                    "content": (
                        f"You are a helpful translator. The following input is a JSON array where each object contains keys 'id', 'start', 'end', and 'text'. "
                        f"Translate the 'text' field of each object into {target_language} while keeping the other keys intact. "
                        "Output only a valid JSON array with these objects, using native characters, do not escape unicode, and no additional commentary."
                    )
                },
                {
                    "role": "user",
                    "content": transcription_str
                }
            ],
            "temperature": 0.3,
            "service_tier": "auto"
        }
        
        response = self.http_client.post(
            f"{self.groq_base_url}/chat/completions",
            timeout=None,
            headers=headers,
            json=payload
        )

        if response.status_code == 200:
            translated_text = response.json()["choices"][0]["message"]["content"].strip()
            try:
                parsed_translation = json.loads(translated_text)
            except json.JSONDecodeError as json_err:
                print("Error decoding JSON:", json_err)
                print("Translation output:", translated_text)
                try:
                    parsed_translation = ast.literal_eval(translated_text)
                except Exception as e:
                    print("Error parsing with literal_eval:", e)
                    return transcription
            return parsed_translation
        else:
            print(f"Groq API Error: {response.status_code} - {response.text}")
            return transcription

    def translate_audio(self, request):
        data = request.get_json(silent=True) or {}
        file_name = data.get("filename", "")
        lang = data.get("lang", "")
        uu_id = data.get("uuid", "")
        transcription = data.get("transcription", [])
        
        def split_chunks(lst, chunk_size):
            for i in range(0, len(lst), chunk_size):
                yield lst[i:i+chunk_size]
        
        # Submit translation tasks concurrently for each chunk.
        futures = [
            self.translation_executor.submit(self.translate_text_groq, chunk, lang)
            for chunk in split_chunks(transcription, 20)
        ]
        merged_translated = []
        for future in futures:
            result = future.result()
            if isinstance(result, list):
                merged_translated.extend(result)
            else:
                merged_translated.append(result)

        self.store_transcription(uu_id, file_name, merged_translated)
        return jsonify({"status": "success", "transcription": merged_translated})
    
    def update_transcription(self, request):
        data = request.get_json(silent=True) or {}
        file_name = data.get("filename")
        uu_id = data.get("uuid")
        segments = data.get('segments', [])
        if not file_name:
            return jsonify({"status": "error", "message": "Filename is missing"}), 400
        self.store_transcription(uu_id, file_name, segments)
        return jsonify({"status": "success"})
    
    def upload(self, request):
        """Uploads a file to the server."""
        file = request.files.get('file')
        if not file:
            return jsonify({"error": "No file provided"}), 400
        
        uploads_dir = os.path.join(os.getcwd(), "uploads/audio_transcription")

        if not os.path.exists(uploads_dir):
            os.makedirs(uploads_dir)
        
        return upload_file(uploads_dir, file, ALLOWED_EXTENSIONS)

    def transcribe_audio(self, request):
        """Handles the audio transcription endpoint and concurrently runs post-processing tasks."""
        
        data = request.get_json(silent=True) or {}
        file_name = data.get("file_name")
        changed_file_name = data.get("changed_file_name")
        uploads_dir = os.path.join(os.getcwd(), "uploads/audio_transcription")
        file_path = os.path.join(uploads_dir, changed_file_name)
        
        try:
            with open(file_path, "rb") as file:  # Open file in binary mode for audio content
                audio_content = file.read()
        except Exception as e:
            return jsonify({"error": str(e)}), 500
        
        uu_id = uuid.uuid4().hex
        language = data.get("lang")
        speakers = data.get("speakers")
        
        result = self.process_audio(
            audio_content=audio_content,
            model='whisper-large-v3',
            language=language
        )

        if "error" in result:
            return jsonify(result), 500
        
        transcription = result.get("segments", [])
        train_data_path = self.store_transcription(uu_id, file_name, transcription)

        if int(speakers) > 0:
            for segment in transcription:
                segment["speaker"] = random.randint(1, int(speakers))
        
        conversation_text = result.get("text", "")
        summarize_future = self.executor.submit(self.chat_assistant.summarize_transcription, conversation_text, language)
        key_points_future = self.executor.submit(self.chat_assistant.extract_key_points, conversation_text, language)

        summarize_result = summarize_future.result()
        key_points_result = key_points_future.result()
        
        assistant_id = self.chat_assistant._create_assistant(train_data_path)
        thread_id = self.chat_assistant._create_thread()
        
        return jsonify({
            "filename": file_name,
            "uuid": uu_id,
            "segments": transcription,
            "dateTime": self.current_date,
            "summarize": summarize_result,
            "key_points": key_points_result,
            "ai_assistant_id": assistant_id,
            "ai_thread_id": thread_id,
            "lang": language
        })