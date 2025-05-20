from flask import Blueprint, request
from app.resources.transcribe import Transcriber 
from app.resources.chat_assistant import ChatAssistant
from utils.upload import upload_file

transcribe_bp = Blueprint('transcribe', __name__)

transcriber_resource = Transcriber()
chat_agent_resource = ChatAssistant()

@transcribe_bp.route('/import_file', methods=['POST'])
def import_file():
    return transcriber_resource.import_file()

@transcribe_bp.route('/audio_to_text', methods=['POST'])
def transcribe_audio():
    return transcriber_resource.transcribe_audio(request)

@transcribe_bp.route('/translate', methods=['POST'])
def translate_audio():
    return transcriber_resource.translate_audio(request)

@transcribe_bp.route('/update', methods=['POST'])
def update_transcription():
    return transcriber_resource.update_transcription(request)

@transcribe_bp.route('/chat_assistant', methods=['POST'])
def chat_assistant():
    return chat_agent_resource.ai_assistant(request)

@transcribe_bp.route('/upload_file', methods=['POST'])
def upload():
    return transcriber_resource.upload(request)