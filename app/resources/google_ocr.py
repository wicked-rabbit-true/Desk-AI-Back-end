import requests
import os
from flask import jsonify
from pathlib import Path
from utils.upload import upload_file

ALLOWED_EXTENSIONS = {'pdf', 'jpg', 'jpeg', 'png', 'gif', 'bmp', 'tiff', 'ico', 'webp', 'heic', 'heif', 'doc', 'docx'}

class GoogleOCR:

    def __init__(self):
        pass

    def process_file(self, request):
        try:
            data = request.get_json(silent=True) or {}
            file_name = data.get("file_name")
            changed_file_name = data.get("changed_file_name")
            
            uploads_dir = os.path.join(os.getcwd(), "uploads/google_ocr")
            local_path = Path(os.path.join(uploads_dir, changed_file_name))
            print("local_path", local_path)
            
            if not local_path.exists():
                return jsonify({"error": f"File {changed_file_name} does not exist"}), 400
            
            with local_path.open("rb") as f:
                files = {"file": (file_name, f, "application/octet-stream")}
                data = {"filename": file_name}

                resp = requests.post(
                    "https://israi.app.n8n.cloud/webhook/ocr-text1",
                    data=data,
                    files=files
                )
            
            resp.raise_for_status()
            ocr_text = resp.text

            if not ocr_text:
                return jsonify({"error": "OCR service returned empty text"}), 500

        except Exception as e:
            ocr_text = f"❌ OCR request failed: {e}"
        
        return jsonify({"original_ocr_text": ocr_text}), 200
    
    def upload(self, request):
        """Uploads a file to the server."""
        file = request.files.get('file')
        if not file:
            return jsonify({"error": "No file provided"}), 400
        
        uploads_dir = os.path.join(os.getcwd(), "uploads/google_ocr")

        if not os.path.exists(uploads_dir):
            os.makedirs(uploads_dir)
        
        return upload_file(uploads_dir, file, ALLOWED_EXTENSIONS)
        

    def create_cleaned_ocr_text(self, request):
        data = request.get_json(silent=True) or {}
        ocr_raw_text = data.get("original_ocr_text")

        try:
            resp = requests.post(
                        "https://israi.app.n8n.cloud/webhook/clean-ocr-result",
                        json={"ocr_output": ocr_raw_text})
            resp.raise_for_status()

            clean_text = resp.text      # adjust if your flow returns JSON
        except Exception as e:
            clean_text = f"❌ GPT process failed: {e}"
            
        return jsonify({"cleaned_ocr_text": clean_text}), 200