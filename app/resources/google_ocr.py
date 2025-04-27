import requests
import os
from flask import jsonify
from pathlib import Path


class GoogleOCR:

    def __init__(self):
        pass

    def process_file(self, request):
        try:
            data = request.get_json(silent=True) or {}
            changed_file_name = data.get("changed_file_name")
            file_name = data.get("file_name")
            
            uploads_dir = Path(os.getcwd()) / "uploads"
            local_path = uploads_dir / changed_file_name
            print("local_path", local_path)
            
            if not local_path.exists():
                return jsonify({"error": f"File {changed_file_name} does not exist"}), 400
            
            with local_path.open("rb") as f:
                files = {"file": (changed_file_name, f, "application/octet-stream")}
                data = {"filename": changed_file_name}
                print(f"files: {files}")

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