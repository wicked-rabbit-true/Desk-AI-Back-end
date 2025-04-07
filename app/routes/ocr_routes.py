from flask import Blueprint, request, jsonify
from app.resources.ocr_transcription import OCR
from flask_jwt_extended import jwt_required

ocr_bp = Blueprint('ocr', __name__)
ocr = OCR()

@ocr_bp.route('/translate', methods=['POST'])
@jwt_required()
def translate_image():
    return ocr.translate_image(request)
