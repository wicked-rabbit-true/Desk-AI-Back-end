import os
import json
import re
from flask import jsonify
from pathlib import Path
from utils.upload import upload_file
from google.cloud import vision
from google.cloud import storage
from google.oauth2 import service_account
from google.auth.exceptions import DefaultCredentialsError
from openai import OpenAI

ALLOWED_EXTENSIONS = {'pdf', 'jpg', 'jpeg', 'png', 'gif', 'bmp', 'tiff', 'ico', 'webp', 'heic', 'heif', 'doc', 'docx'}
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

class GoogleOCR:
    def __init__(self):
        try:
            # First try to use service account credentials
            credentials_path = os.getenv('GOOGLE_APPLICATION_CREDENTIALS', '')
            if credentials_path and os.path.exists(credentials_path):
                credentials = service_account.Credentials.from_service_account_file(credentials_path)
                self.client = vision.ImageAnnotatorClient(credentials=credentials)
                self.storage_client = storage.Client(credentials=credentials)
            else:
                # If no service account file, try to use application default credentials
                self.client = vision.ImageAnnotatorClient()
                self.storage_client = storage.Client()
            
            # Initialize OpenAI client
            if not OPENAI_API_KEY:
                raise Exception("OPENAI_API_KEY environment variable is not set")
            self.open_ai_client = OpenAI(api_key=OPENAI_API_KEY)
                
        except DefaultCredentialsError:
            raise Exception(
                "Google Cloud credentials not found. Please set up credentials by either:\n"
                "1. Setting GOOGLE_APPLICATION_CREDENTIALS environment variable to point to your service account key file, or\n"
                "2. Running 'gcloud auth application-default login' to set up application default credentials"
            )

    def process_file(self, request):
        try:
            data = request.get_json(silent=True) or {}
            file_name = data.get("file_name")
            changed_file_name = data.get("changed_file_name")
            
            uploads_dir = os.path.join(os.getcwd(), "uploads/google_ocr")
            local_path = Path(os.path.join(uploads_dir, changed_file_name))
            
            if not local_path.exists():
                return jsonify({"error": f"File {changed_file_name} does not exist"}), 400

            # Check if file is PDF or TIFF
            file_extension = changed_file_name.lower().split('.')[-1]
            if file_extension in ['pdf', 'tiff', 'tif', 'doc', 'docx']:
                return self._process_document(local_path)
            else:
                return self._process_image(local_path)

        except Exception as e:
            return jsonify({"error": f"OCR request failed: {str(e)}"}), 500

    def _process_image(self, local_path):
        """Process image files using standard text detection"""
        with local_path.open("rb") as f:
            content = f.read()

        image = vision.Image(content=content)
        response = self.client.text_detection(image=image)
        texts = response.text_annotations

        if not texts:
            return jsonify({"error": "No text detected in the image"}), 400

        ocr_text = texts[0].description
        if not ocr_text:
            return jsonify({"error": "OCR service returned empty text"}), 500

        return jsonify({"original_ocr_text": ocr_text}), 200

    def _process_document(self, local_path):
        """Process PDF/TIFF files using async batch annotation"""
        try:

            # Get bucket name from environment variable or use default
            bucket_name = os.getenv('GOOGLE_CLOUD_STORAGE_BUCKET', 'ocr-upload-jerusalem-post')

            bucket = self.storage_client.get_bucket(bucket_name)

            # Upload file to GCS
            blob = bucket.blob(f"ocr_input/{local_path.name}")
            blob.upload_from_filename(str(local_path))

            # Set up the async request
            gcs_source_uri = f"gs://{bucket_name}/ocr_input/{local_path.name}"
            gcs_destination_uri = f"gs://{bucket_name}/ocr_output/{local_path.name}"

            # Configure the request
            feature = vision.Feature(type_=vision.Feature.Type.DOCUMENT_TEXT_DETECTION)
            gcs_source = vision.GcsSource(uri=gcs_source_uri)
            input_config = vision.InputConfig(
                gcs_source=gcs_source,
                mime_type="application/pdf" if local_path.suffix.lower() == '.pdf' else "image/tiff"
            )

            gcs_destination = vision.GcsDestination(uri=gcs_destination_uri)
            output_config = vision.OutputConfig(
                gcs_destination=gcs_destination,
                batch_size=2
            )

            async_request = vision.AsyncAnnotateFileRequest(
                features=[feature],
                input_config=input_config,
                output_config=output_config
            )

            # Make the async request
            operation = self.client.async_batch_annotate_files(requests=[async_request])
            print("Waiting for the operation to finish.")
            operation.result(timeout=420)

            # Process the results
            prefix = f"ocr_output/{local_path.name}"
            blob_list = [
                blob for blob in list(bucket.list_blobs(prefix=prefix))
                if not blob.name.endswith("/")
            ]

            if not blob_list:
                return jsonify({"error": "No output files generated"}), 500

            # Combine text from all output files
            full_text = ""
            for output_blob in blob_list:
                json_string = output_blob.download_as_bytes().decode("utf-8")
                response = json.loads(json_string)
                
                for page_response in response["responses"]:
                    if "fullTextAnnotation" in page_response:
                        full_text += page_response["fullTextAnnotation"]["text"] + "\n"

            # Clean up GCS files
            blob.delete()
            for output_blob in blob_list:
                output_blob.delete()

            if not full_text:
                return jsonify({"error": "No text detected in the document"}), 400

            return jsonify({"original_ocr_text": full_text}), 200

        except Exception as e:
            return jsonify({"error": f"Document processing failed: {str(e)}"}), 500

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

        if not ocr_raw_text:
            return jsonify({"error": "No OCR text provided"}), 400

        prompt = """You are a Hebrew-language document formatter for the statutory publications department of a newspaper.
                    Your job is to take raw OCR output from legal or government notices and return a clean, well-formatted body of text in Hebrew — ready for publication in a legal print layout.

                    ❗ VERY IMPORTANT: The text you receive is legally approved by the client.  
                    DO NOT, under any circumstances, rewrite, rephrase, adjust, or change the wording.  
                    Return the text as-is, with formatting only.

                    Instructions:
                    - Preserve multi-line titles at the top
                    - Insert a horizontal line (----------------------) beneath the title section
                    - Place section headers (e.g., מטרת התכנית:) on their own line, surrounded with double asterisks: *מטרת התכנית:*
                    - Sub-headers (e.g., מחוז: דרום) should appear on their own lines as well
                    - Use empty lines between logical sections
                    - Use ** to bold names and titles in the signature block (e.g., **נתן אלנתן**)
                    - If the signatory name and title appear, bold them exactly as written.  
                    If no signature is found, do not insert anything. Do not guess or complete.
                    - Include legal footnotes only if they appear in the OCR input
                    - Do not include any line such as "סרוק לצפייה במסמכים" or barcode instructions unless they are explicitly found in the input
                    - Remove all noise: timestamps, email metadata, scanner markers, page numbers, file names
                    - Fix only obvious OCR character issues (e.g., "תמיימ" → "תמ\"מ"), and only when certain
                    - Restore logical order if elements (like date or footer) appear in the wrong position

                    Formatting:
                    * Hebrew only  
                    * Use double asterisks (**) only for section titles and names  
                    * Do not bold regular body content  
                    * No HTML or markdown beyond **  
                    * Do not include notes, summaries, or explanations

                    Raw OCR text to format:
                    {ocr_raw_text}

                    Please format the text according to the instructions above. Return only the formatted text, with no additional explanations or notes.""".format(ocr_raw_text=ocr_raw_text)

        response = self.open_ai_client.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "You are a professional Hebrew document formatter specializing in legal notices."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=4000
        )

        clean_text = response.choices[0].message.content.strip()

        if not clean_text:
            return jsonify({"error": "Failed to generate cleaned text"}), 500

        return jsonify({"cleaned_ocr_text": clean_text}), 200

       