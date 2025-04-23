import os
import base64
import re
import json
import ast
from openai import OpenAI
from flask import jsonify
from mistralai import Mistral
import concurrent.futures

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'pdf', 'doc', 'docx'}
MISTRAL_API_KEY = os.getenv('MISTRAL_API_KEY', "feh581pdBOsp4gUvTaMjXcdpgo1aQkIf")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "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")

class OCR:
    def __init__(self):
        self.openai_client = OpenAI(api_key=OPENAI_API_KEY)
        self.mistral_client = Mistral(api_key=MISTRAL_API_KEY)
        self.allowed_extensions = ALLOWED_EXTENSIONS

    def allowed_file(self, filename):
        return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

    def get_mime_type(self, filename):
        extension = filename.rsplit('.', 1)[1].lower()
        mime_types = {
            'png': 'image/png',
            'jpg': 'image/jpeg',
            'jpeg': 'image/jpeg',
            'gif': 'image/gif',
            'bmp': 'image/bmp',
            'pdf': 'application/pdf',
            'doc': 'application/msword',
            'docx': 'application/msword'
        }
        return mime_types.get(extension, 'application/octet-stream')

    def safe_parse_json(self, raw):
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            print("Initial JSON parse failed, trying minor fixes...")

            # Remove markdown block if present
            raw = raw.strip()
            if raw.startswith("```json"):
                raw = raw.removeprefix("```json").removesuffix("```").strip()
            elif raw.startswith("```"):
                raw = raw.removeprefix("```").removesuffix("```").strip()

            # Fix: Add missing comma between fields
            raw = re.sub(r'("originalText":\s*".+?")\s*("translatedText":)', r'\1,\2', raw)

            try:
                return json.loads(raw)
            except json.JSONDecodeError as e2:
                print("Final JSON parse failed:", e2)
                return None

    def parse_mistral_ocr_with_gpt(self, mistral_markdown: str):
        response = self.openai_client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a text generator assistant.\n"
                        "You will receive markdown content from OCR, which includes timestamps, descriptions of video segments, and commentary.\n"
                        "For each timestamped block, wrap the content in a JSON structure without changing any of the original content.\n"
                        "Return ONLY a valid JSON object like:\n"
                        "{ \"transcriptions\": [ {\"time\": \"00:00:00\", \"originalText\": \"...\"}, ... ] }\n"
                        "Do NOT include markdown blocks like ```json. Use valid JSON only. No commentary."
                    )
                },
                {
                    "role": "user",
                    "content": mistral_markdown
                }
            ]
        )

        raw = response.choices[0].message.content.strip()
        
        parsed = self.safe_parse_json(raw)

        # Accept either a wrapped object or a direct array
        if isinstance(parsed, dict) and "transcriptions" in parsed:
            return parsed["transcriptions"]
        elif isinstance(parsed, list):
            return parsed
        else:
            print("Failed to extract valid 'transcriptions' key.")
            return []

    def process_with_mistral(self, file, filename):
        
        base64_image = base64.b64encode(file.read()).decode('utf-8')
        mime_type = self.get_mime_type(filename)

        if mime_type in ['application/pdf', 'application/msword']:
            ocr_response = self.mistral_client.ocr.process(
                model="mistral-ocr-latest",
                document={"type": "document_url", "document_url": f"data:{mime_type};base64,{base64_image}"},
                include_image_base64=True
            )
        else:
            ocr_response = self.mistral_client.ocr.process(
                model="mistral-ocr-latest",
                document={"type": "image_url", "image_url": f"data:{mime_type};base64,{base64_image}"}
            )

        print("ocr_response", ocr_response)

        mistral_markdown = "\n".join(page.markdown for page in ocr_response.pages)
        final_transcriptions = self.parse_mistral_ocr_with_gpt(mistral_markdown)
        return final_transcriptions

    def transcribe(self, request):
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400

        file = request.files['file']

        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400

        if not self.allowed_file(file.filename):
            return jsonify({'error': 'File type not allowed'}), 400

        transcriptions = self.process_with_mistral(file, file.filename)

        return jsonify({'transcriptions': transcriptions})

    def translate_with_gpt(self, transcriptions, model):
        # Ensure transcriptions is a list
        if not isinstance(transcriptions, list):
            transcriptions = [transcriptions]

        # Function to translate a single transcription
        def translate_single(transcription):
            transcriptions_str = json.dumps([transcription], ensure_ascii=False)
            response = self.openai_client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content":  "You are a helpful translator. The following input is a JSON array where each object contains keys 'time', 'originalText'."
                                    "Translate the 'originalText' field of each object into Hebrew while keeping the other keys intact and add translatedText key with the translated text. "
                                    "Output only a valid JSON array with these objects, using native characters, do not escape unicode, and no additional commentary."
                                     "Return ONLY a valid JSON object like:\n"
                                    "{ \"transcriptions\": [ {\"time\": \"00:00:00\", \"originalText\": \"...\", \"translatedText\": \"...\"}, ... ] }\n"
                                    "Do NOT include markdown blocks like ```json. Use valid JSON only. No commentary."
                    },
                    {
                        "role": "user",
                        "content": transcriptions_str
                    }
                ]
            )
            raw = response.choices[0].message.content.strip()
            parsed = self.safe_parse_json(raw)
            if isinstance(parsed, dict) and "transcriptions" in parsed:
                return parsed["transcriptions"][0]
            elif isinstance(parsed, list):
                return parsed[0]
            else:
                print("Failed to extract valid 'transcriptions' key.")
                return None

        # Use ThreadPoolExecutor to process translations in parallel
        with concurrent.futures.ThreadPoolExecutor() as executor:
            results = list(executor.map(translate_single, transcriptions))

        # Filter out any None results
        return [result for result in results if result is not None]

    def translate(self, request):
        data = request.get_json(silent=True) or {}
        transcriptions = data.get("transcriptions")
        model = data.get("model")
        
        if 'transcriptions' not in data:
            return jsonify({'error': 'No transcriptions provided'}), 400

        translated_transcriptions = self.translate_with_gpt(transcriptions, model)

        return jsonify({'transcriptions': translated_transcriptions})
