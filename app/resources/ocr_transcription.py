import os
import io
import base64
import re
import json
import fitz  # PyMuPDF
from openai import OpenAI
from flask import jsonify
from mistralai import Mistral
from pdf2image import convert_from_bytes
from PIL import Image

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'pdf', 'doc', 'docx'}
MISTRAL_API_KEY = os.getenv('MISTRAL_API_KEY', "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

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

    def parse_and_translate_mistral_with_gpt(self, mistral_markdown: str):
        response = self.openai_client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a video scripting assistant.\n"
                        "You will receive markdown content from OCR. It includes timestamps and descriptions of video segments.\n"
                        "For each timestamped block, generate a clear natural-language description of what's happening.\n"
                        "Then translate that description into Hebrew.\n\n"
                        "Return ONLY a valid JSON object like:\n"
                        "Do not change any content so just keep as it is.\n"
                        "{ \"transcriptions\": [ {\"time\": \"00:00:00\", \"originalText\": \"...\", \"translatedText\": \"...\"}, ... ] }\n"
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

        mistral_markdown = "\n".join(page.markdown for page in ocr_response.pages)
        final_transcriptions = self.parse_and_translate_mistral_with_gpt(mistral_markdown)
        return final_transcriptions

    def convert_pdf_to_images(self, pdf_bytes, mime_type):
        images = []
        if mime_type == "application/pdf":
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        elif mime_type == "application/msword":
            doc = fitz.open(stream=pdf_bytes, filetype="doc")

        for page_index in range(len(doc)):
            page = doc.load_page(page_index)
            pix = page.get_pixmap(dpi=300)
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            images.append(img)

        return images

    def process_with_gpt(self, file, filename):
        mime_type = self.get_mime_type(filename)
        file_bytes = file.read()

        if mime_type in ["application/pdf", "application/msword"]:
            images = self.convert_pdf_to_images(file_bytes, mime_type)
        else:
            images = [Image.open(io.BytesIO(file_bytes))]

        all_transcriptions = []
        for image in images:
            buffered = io.BytesIO()
            image.save(buffered, format="PNG")
            img_base64 = base64.b64encode(buffered.getvalue()).decode('utf-8')

            response = self.openai_client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are an expert video scene summarizer and translator.\n"
                            "You will receive an image with timestamps and scene descriptions.\n"
                            "Generate a clear description for each timestamp, and translate it into Hebrew.\n"
                            "Output must be a raw JSON object like:\n"
                            "Do not change any content so just keep as it is.\n"
                            "{ \"transcriptions\": [ {\"time\": \"00:00:00\", \"originalText\": \"...\", \"translatedText\": \"...\"}, ... ] }\n"
                            "Use valid JSON. Native Hebrew. No markdown like ```json. No extra formatting."
                        )
                    },
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{img_base64}"
                                }
                            }
                        ]
                    }
                ]
            )

            raw = response.choices[0].message.content.strip()

            parsed_json = self.safe_parse_json(raw)

            if isinstance(parsed_json, dict) and "transcriptions" in parsed_json:
                all_transcriptions.extend(parsed_json["transcriptions"])
            elif isinstance(parsed_json, list):
                all_transcriptions.extend(parsed_json)
            else:
                print("GPT response did not contain valid transcription format.")

        return all_transcriptions

    def translate_image(self, request):
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400

        file = request.files['file']
        translator = request.form.get('translator', 'gpt')

        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400

        if not self.allowed_file(file.filename):
            return jsonify({'error': 'File type not allowed'}), 400

        if translator == 'mistral':
            transcriptions = self.process_with_mistral(file, file.filename)
        else:
            transcriptions = self.process_with_gpt(file, file.filename)

        return jsonify({'transcriptions': transcriptions})
