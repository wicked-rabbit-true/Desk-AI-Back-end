import os
import base64
import requests
import re
from openai import OpenAI
from flask import jsonify

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'pdf'}
MISTRAL_API_KEY = os.getenv('MISTRAL_API_KEY')
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

class OCR:
    def __init__(self):
        self.client = OpenAI(api_key=OPENAI_API_KEY)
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

    def translate_to_hebrew(self, text_with_timing):
        # Use GPT for batch translation with timing preservation
        response = self.client.chat.completions.create(
            model="gpt-4",
            messages=[
                {
                    "role": "system",
                    "content": "You are a professional translator. Translate the following text to Hebrew. Each line starts with a timestamp in [HH:MM:SS] format. Keep the timestamps exactly as they are and only translate the text that follows them. Return the translations in the same format, with each translation on a new line."
                },
                {
                    "role": "user",
                    "content": text_with_timing
                }
            ]
        )
        return response.choices[0].message.content.strip()

    def parse_mistral_markdown(self, response):
        print("response", response['pages'])
        transcriptions = []
        # Combine all pages' markdown content
        full_markdown = "\n".join(page['markdown'] for page in response['pages'])
        
        # Split into lines and process
        lines = full_markdown.split('\n')
        current_text = ""
        current_time = None
        
        for line in lines:
            # Skip table headers and empty lines
            if line.startswith('| :--:') or not line.strip():
                continue
                
            # Check if line contains a timestamp
            time_match = re.search(r'\| (\d{2}\.\d{2}\.\d{2}) \|', line)
            if time_match:
                # If we have a previous text block, add it to transcriptions
                if current_time and current_text.strip():
                    # Convert time format from MM.SS.mm to MM:SS:00
                    time_parts = current_time.split('.')
                    formatted_time = f"00:{time_parts[0]}:{time_parts[1]}"
                    
                    transcriptions.append({
                        'time': formatted_time,
                        'originalText': current_text.strip(),
                        'translatedText': current_text.strip()
                    })
                
                current_time = time_match.group(1)
                current_text = ""
            
            # Extract text from the COMMENTARY column
            commentary_match = re.search(r'\|.*?\|.*?\|.*?\|(.*?)\|', line)
            if commentary_match:
                text = commentary_match.group(1).strip()
                if text and text != 'END':
                    # Clean up the text
                    text = re.sub(r'<br>', ' ', text)  # Replace <br> with space
                    text = re.sub(r'\s+', ' ', text)  # Normalize whitespace
                    current_text += text + " "
        
        # Add the last text block if exists
        if current_time and current_text.strip():
            time_parts = current_time.split('.')
            formatted_time = f"00:{time_parts[0]}:{time_parts[1]}"
            transcriptions.append({
                'time': formatted_time,
                'originalText': current_text.strip(),
                'translatedText': current_text.strip()
            })
        
        return transcriptions

    def process_with_mistral(self, file, filename):
        # Convert file to base64
        image_base64 = base64.b64encode(file.read()).decode('utf-8')
        mime_type = self.get_mime_type(filename)
        
        headers = {
            'Authorization': f'Bearer {MISTRAL_API_KEY}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            "model": "mistral-ocr-latest",
            "document": {
                "document_url": f"data:{mime_type};base64,{image_base64}",
                "type": "document_url"
            },
            "include_image_base64": False
        }
        
        response = requests.post(
            'https://api.mistral.ai/v1/ocr',
            headers=headers,
            json=payload
        )
        
        if response.status_code != 200:
            raise Exception(f"Mistral API error: {response.text}")
        
        response_data = response.json()
        transcriptions = self.parse_mistral_markdown(response_data)
        
        # Prepare text with timing for batch translation
        text_with_timing = "\n".join([
            f"[{trans['time']}] {trans['originalText']}"
            for trans in transcriptions
        ])
        
        # Get translations in batch
        translated_text = self.translate_to_hebrew(text_with_timing)
        
        # Parse translations back into transcriptions
        translated_lines = translated_text.split('\n')
        for i, line in enumerate(translated_lines):
            if i < len(transcriptions):
                # Extract translated text (everything after the timestamp)
                time_match = re.search(r'\[(.*?)\]', line)
                if time_match:
                    translated_text = line[line.find(']') + 1:].strip()
                    transcriptions[i]['translatedText'] = translated_text
        
        return transcriptions

    def process_with_gpt(self, file, filename):
        # Convert file to base64
        image_base64 = base64.b64encode(file.read()).decode('utf-8')
        mime_type = self.get_mime_type(filename)
        
        response = self.client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": "Please extract the text from this document image and return the result as a single string, no other output",
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{image_base64}"
                            },
                        },
                    ],
                }
            ],
        )
        
        return response.choices[0].message.content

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
            result = self.process_with_gpt(file, file.filename)
            # Process GPT API response
            lines = result.split('\n')
            for i, line in enumerate(lines):
                if line.strip():
                    time = f"00:{str(i+1).zfill(2)}:00"
                    translated_text = self.translate_to_hebrew(line.strip())
                    transcriptions.append({
                        'time': time,
                        'originalText': line.strip(),
                        'translatedText': translated_text
                    })
        
        return jsonify({
            'transcriptions': transcriptions
        })
