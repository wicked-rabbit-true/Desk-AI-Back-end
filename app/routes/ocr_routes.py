from flask import Blueprint, request, jsonify
from app.resources.ocr_transcription import OCR
from flask_jwt_extended import jwt_required

ocr_bp = Blueprint('ocr', __name__)
ocr = OCR()

@ocr_bp.route('/transcribe', methods=['POST'])
@jwt_required()
def transcribe():
    return ocr.transcribe(request)

@ocr_bp.route('/translate', methods=['POST'])
@jwt_required()
def translate():
    return ocr.translate(request)
