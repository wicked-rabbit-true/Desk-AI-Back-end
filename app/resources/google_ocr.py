import os
from pathlib import Path
from flask import jsonify, Request
from google.cloud import vision, storage
from google.oauth2 import service_account
from google.auth.exceptions import DefaultCredentialsError
from openai import OpenAI
from utils.upload import upload_file
import fitz  # PyMuPDF
import io
import time
import json

ALLOWED_EXTENSIONS = {'pdf', 'jpg', 'jpeg', 'png', 'gif', 'bmp', 'tiff', 'ico', 'webp', 'heic', 'heif', 'doc', 'docx'}
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise Exception("OPENAI_API_KEY environment variable is not set")

class GoogleOCR:
    def __init__(self):
        try:
            credentials_path = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
            if credentials_path and os.path.exists(credentials_path):
                credentials = service_account.Credentials.from_service_account_file(credentials_path)
                self.client = vision.ImageAnnotatorClient(credentials=credentials)
                self.storage_client = storage.Client(credentials=credentials)
            else:
                self.client = vision.ImageAnnotatorClient()
                self.storage_client = storage.Client()
            
            self.open_ai_client = OpenAI(api_key=OPENAI_API_KEY)
            self.bucket_name = os.getenv('GOOGLE_CLOUD_STORAGE_BUCKET')
            self.bucket = self.storage_client.get_bucket(self.bucket_name)

        except DefaultCredentialsError:
            raise Exception(
                "Google Cloud credentials not found. Please set up credentials by either:\n"
                "1. Setting GOOGLE_APPLICATION_CREDENTIALS environment variable to point to your service account key file, or\n"
                "2. Running 'gcloud auth application-default login' to set up application default credentials"
            )

    @staticmethod
    def allowed_file(filename: str) -> bool:
        return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

    def process_file(self, request: Request):
        data = request.get_json(silent=True) or {}
        changed_file_name = data.get("changed_file_name")

        if not changed_file_name or not self.allowed_file(changed_file_name):
            return jsonify({"error": "Invalid or missing file name or unsupported file extension"}), 400

        uploads_dir = os.path.join(os.getcwd(), "uploads/google_ocr")
        local_path = Path(uploads_dir) / changed_file_name
        
        if not local_path.exists():
            return jsonify({"error": f"File {changed_file_name} does not exist"}), 400

        ext = local_path.suffix.lower()
        if ext in ['.pdf', '.tiff', '.tif', '.doc', '.docx']:
            return self._process_document(local_path)
        else:
            return self._process_image(local_path)

    def _process_image(self, local_path: Path):
        try:
            with local_path.open("rb") as f:
                content = f.read()

            image = vision.Image(content=content)
            response = self.client.text_detection(image=image)

            if response.error.message:
                return jsonify({"error": f"Google Vision API error: {response.error.message}"}), 500

            texts = response.text_annotations
            if not texts:
                return jsonify({"error": "No text detected in the image"}), 400

            ocr_text = texts[0].description
            if not ocr_text:
                return jsonify({"error": "OCR service returned empty text"}), 500

            return jsonify({"original_ocr_text": ocr_text}), 200
        except Exception as e:
            return jsonify({"error": f"Failed to process image: {str(e)}"}), 500

    def _process_document(self, local_path: Path):
        try:

            print("start uploading file to bucket")

            # Upload file to GCS
            blob = self.bucket.blob(f"ocr_input/{local_path.name}")
            blob.upload_from_filename(str(local_path))
            
            print("finished uploading")

            # Set up the async request
            gcs_source_uri = f"gs://{self.bucket_name}/ocr_input/{local_path.name}"
            gcs_destination_uri = f"gs://{self.bucket_name}/ocr_output/{local_path.name}"

            # Configure the request
            feature = vision.Feature(type_=vision.Feature.Type.DOCUMENT_TEXT_DETECTION)
            gcs_source = vision.GcsSource(uri=gcs_source_uri)
            
            input_config = vision.InputConfig(
                gcs_source=gcs_source,
                mime_type="application/pdf"
            )

            print("finished setting up the request")

            gcs_destination = vision.GcsDestination(uri=gcs_destination_uri)
            output_config = vision.OutputConfig(
                gcs_destination=gcs_destination,
                batch_size=10
            )

            async_request = vision.AsyncAnnotateFileRequest(
                features=[feature],
                input_config=input_config,
                output_config=output_config
            )

            # Make the async request
            operation = self.client.async_batch_annotate_files(requests=[async_request])
            
            print("waiting for finishing operation")
            
            # Wait for completion
            start_time = time.time()
            while not operation.done():
                if time.time() - start_time > 180:  # 3 minutes timeout
                    raise Exception("OCR operation timed out")
                time.sleep(2)

            # Get output files
            prefix = f"ocr_output/{local_path.name}"
            blob_list = [blob for blob in list(self.bucket.list_blobs(prefix=prefix)) if not blob.name.endswith("/")]

            # Extract text from all output files
            full_text = ""
            for output_blob in blob_list:
                json_string = output_blob.download_as_bytes().decode("utf-8")
                response = json.loads(json_string)
                for page_response in response["responses"]:
                    if "fullTextAnnotation" in page_response:
                        full_text += page_response["fullTextAnnotation"]["text"] + "\n"

            print("waiting for getting full_text")

            # Clean up GCS files
            blob.delete()
            for output_blob in blob_list:
                output_blob.delete()

            if not full_text:
                return jsonify({"error": "No text detected in the document"}), 400

            return jsonify({"original_ocr_text": full_text}), 200

        except Exception as e:
            return jsonify({"error": f"Failed to process document: {str(e)}"}), 500

    def upload(self, request: Request):
        file = request.files.get('file')
        if not file:
            return jsonify({"error": "No file provided"}), 400

        if not self.allowed_file(file.filename):
            return jsonify({"error": "File type not allowed"}), 400

        uploads_dir = os.path.join(os.getcwd(), "uploads/google_ocr")
        os.makedirs(uploads_dir, exist_ok=True)
        
        return upload_file(uploads_dir, file, ALLOWED_EXTENSIONS)

    def create_cleaned_ocr_text(self, request: Request):
        data = request.get_json(silent=True) or {}
        ocr_raw_text = data.get("original_ocr_text")

        if not ocr_raw_text:
            return jsonify({"error": "No OCR text provided"}), 400

        prompt = f"""You are a Hebrew document formatter. Format text exactly as provided, changing only formatting.
                    Format this Hebrew legal document for publication. DO NOT change any wording, only format.
                    Rules:
                    1. Keep original text exactly as is
                    2. Format:
                    - Titles at top
                    - Horizontal line after title
                    - Headers on new lines with ** (e.g., **מטרת התכנית:**)
                    - Sub-headers on new lines
                    - Empty lines between sections
                    - Bold names in signature block with **
                    - Remove timestamps, metadata, page numbers
                    - Fix obvious OCR errors only
                    - Hebrew text only
                    - No HTML/markdown except **

                    Text to format:
                    {ocr_raw_text}"""

        try:
            estimated_tokens = len(ocr_raw_text) // 4
            max_tokens = min(estimated_tokens * 2, 2000)
            
            response = self.open_ai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "assistant", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=max_tokens,
                timeout=30
            )

            clean_text = response.choices[0].message.content.strip()

            if not clean_text:
                return jsonify({"error": "Failed to generate cleaned text"}), 500

            return jsonify({"cleaned_ocr_text": clean_text}), 200
        except Exception as e:
            return jsonify({"error": f"OpenAI API error: {str(e)}"}), 500