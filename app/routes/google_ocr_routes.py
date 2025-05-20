from flask import Blueprint, request, jsonify
from app.resources.google_ocr import GoogleOCR
from flask_jwt_extended import jwt_required
from utils.upload import upload_file

google_ocr_bp = Blueprint('google-ocr', __name__)
google_ocr = GoogleOCR()

@google_ocr_bp.route('/get_ocr_text', methods=['POST'])
@jwt_required()
def get_ocr_text():
    return google_ocr.process_file(request)

@google_ocr_bp.route('/create_cleaned_ocr_text', methods=['POST'])
@jwt_required()
def create_cleaned_ocr_text():
    return google_ocr.create_cleaned_ocr_text(request)

@google_ocr_bp.route('/upload_file', methods=['POST'])
@jwt_required()
def upload():
    return google_ocr.upload(request)