from flask import Blueprint, request
from app.resources.video_transcription import VideoTranscription

video_transcription_bp = Blueprint('video_transcription', __name__)

video_transcription_resource = VideoTranscription()

@video_transcription_bp.route('/upload', methods=['POST'])
def upload_video():
    return video_transcription_resource.upload_video(request)

@video_transcription_bp.route('/transcribe', methods=['POST'])
def transcribe_video():
    return video_transcription_resource.transcribe_video(request)

@video_transcription_bp.route('/translate', methods=['POST'])
def translate_video():
    return video_transcription_resource.translate_video(request)

