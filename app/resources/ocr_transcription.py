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

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'pdf'}
MISTRAL_API_KEY = os.getenv('MISTRAL_API_KEY')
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
            'pdf': 'application/pdf'
        }
        return mime_types.get(extension, 'application/octet-stream')

    def is_hebrew(self, text):
        # Check if text contains Hebrew characters (Unicode range for Hebrew)
        hebrew_range = re.compile(r'[\u0590-\u05FF]')
        return bool(hebrew_range.search(text))

    def translate_to_hebrew(self, ocr_transcription):

        transcription_str = json.dumps(ocr_transcription, ensure_ascii=False)

        # Use GPT for batch translation with timing preservation
        response = self.openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                     "content": (
                        f"You are a helpful translator. The following input is a JSON array where each object contains keys 'time', 'originalText', 'translatedText'."
                        f"Translate the 'translatedText' field of each object into Hebrew while keeping the other keys intact. "
                        "Output only a valid JSON array with these objects, using native characters, do not escape unicode, and no additional commentary."
                    )
                },
                {
                    "role": "user",
                    "content": transcription_str
                }
            ]
        )

        translated_json_obj = response.choices[0].message.content.strip()
       
        try:
            # Parse the JSON string into a Python object
            parsed_translation = json.loads(translated_json_obj)
        except json.JSONDecodeError as json_err:
            print("Error decoding JSON:", json_err)
            print("Translation output:", translated_json_obj)
            return ocr_transcription

        return parsed_translation

    def parse_mistral_markdown(self, response):

        transcriptions = []
        full_markdown = "\n".join(page.markdown for page in response.pages)

        lines = full_markdown.split('\n')
        current_text = ""
        current_time = None

        for line in lines:
            # Skip table formatting lines and empty lines
            if line.startswith('| :--:') or not line.strip() or line.strip() == '|':
                continue
            
            # Try to extract time in various formats
            time_patterns = [
                r'\| (\d{2}\.\d{2} \.\d{2}) \|',  # Format: 00.00 .00
                r'\| (\d{2}:\d{2}:\d{2}) \|',     # Format: 00:00:00
                r'\| (\d{2}\.\d{2}\.\d{2}) \|'    # Format: 00.00.00
            ]
            
            time_found = False
            for pattern in time_patterns:
                time_match = re.search(pattern, line)
                if time_match:
                    
                    # If we have a previous text block, add it to transcriptions
                    if current_time and current_text.strip():
                        # Convert time format to consistent HH:MM:SS
                        time_str = current_time.replace(' ', '').replace('.', ':')
                        
                        transcriptions.append({
                            'time': time_str,
                            'originalText': current_text.strip(),
                            'translatedText': current_text.strip()
                        })
                    
                    current_time = time_match.group(1)
                    current_text = ""
                    time_found = True
                    break
            
            if not time_found:
                # Extract text from any column that contains content
                text_parts = []
                parts = line.split('|')
                for part in parts[1:-1]:  # Skip first and last empty parts from split
                    text = part.strip()
                    if text and text not in ['END', 'COMMENTARY'] and not text.startswith('('):
                        text = re.sub(r'<br>', ' ', text)  # Replace <br> with space
                        text = re.sub(r'\s+', ' ', text)   # Normalize whitespace
                        text_parts.append(text)
                
                if text_parts:
                    current_text += ' '.join(text_parts) + " "
        
        # Add the last text block if exists
        if current_time and current_text.strip():
            time_str = current_time.replace(' ', '').replace('.', ':')
            if len(time_str.split(':')) == 2:
                time_str = f"00:{time_str}"
            
            transcriptions.append({
                'time': time_str,
                'originalText': current_text.strip(),
                'translatedText': current_text.strip()
            })
        
        return transcriptions

    def process_with_mistral(self, file, filename):
        
        base64_image = base64.b64encode(file.read()).decode('utf-8')
        mime_type = self.get_mime_type(filename)
        
        if mime_type == 'application/pdf':

            ocr_response = self.mistral_client.ocr.process(
                model="mistral-ocr-latest",
                document={
                    "type": "document_url",
                    "document_url": f"data:{mime_type};base64,{base64_image}" 
                },
                include_image_base64=True
            )
        else:
            ocr_response = self.mistral_client.ocr.process(
                model="mistral-ocr-latest",
                document={
                    "type": "image_url",
                    "image_url": f"data:{mime_type};base64,{base64_image}" 
                },
            )

        transcriptions = self.parse_mistral_markdown(ocr_response)
        
        translated_json = self.translate_to_hebrew(transcriptions)

        return translated_json
    
    def convert_pdf_to_images(self, pdf_bytes):
        images = []
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")

        for page_index in range(len(doc)):
            page = doc.load_page(page_index)
            pix = page.get_pixmap(dpi=300)
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            images.append(img)

        return images
 
    def process_with_gpt(self, file, filename):
        mime_type = self.get_mime_type(filename)
        file_bytes = file.read()

        # Convert PDF to images, or use single image
        if mime_type == "application/pdf":
            images = self.convert_pdf_to_images(file_bytes)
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
                            "You are an expert transcription assistant.\n"
                            "You will receive a document containing video subtitles or script with timestamps.\n"
                            "Extract the content into a JSON array where each entry is an object with the following fields:\n"
                            "- time: the timestamp (hh:mm:ss)\n"
                            "- originalText: the COMMENTARY body text from that timestamp\n"
                            "- translatedText: same as originalText\n\n"
                            "Return a single JSON object:\n"
                            "{ \"transcriptions\": [ {\"time\": \"00:00:00\", \"originalText\": \"...\", \"translatedText\": \"...\"}, ... ] }\n\n"
                            "Do not include markdown (eg.,  ```json ```) or any explanation. Output pure JSON only."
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

            # Debug print to check the raw response content
            print("GPT raw response content:", response.choices[0].message.content.strip())

            # Correct the conditional check for empty response
            if response.choices[0].message.content.strip():
                parsed_json = json.loads(response.choices[0].message.content.strip())
                page_transcriptions = parsed_json.get("transcriptions", [])
                all_transcriptions.extend(page_transcriptions)
            else:
                print("Received empty response from GPT model. Skipping this image.")
                continue

        translated_output = self.translate_to_hebrew(all_transcriptions)

        return translated_output

    def translate_image(self, request):
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        translator = request.form.get('translator', 'gpt')
        lang = request.form.get('lang', 'en')
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
            
        if not self.allowed_file(file.filename):
            return jsonify({'error': 'File type not allowed'}), 400

        transcriptions = []
        
        if translator == 'mistral':
            transcriptions = self.process_with_mistral(file, file.filename)
        else:  # GPT

            transcriptions = self.process_with_gpt(file, file.filename)
            print("translated_text", transcriptions)

        return jsonify({
            'transcriptions': transcriptions
        })
