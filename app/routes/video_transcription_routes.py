import os
from flask import Blueprint, request, send_from_directory
from flask_jwt_extended import jwt_required
from app.resources.video_transcription import VideoTranscription

video_bp = Blueprint('video_transcription', __name__)
video_resource = VideoTranscription()

@video_bp.route('/upload', methods=['POST'])
def upload_file():
    return video_resource.upload(request)

@video_bp.route('/transcribe', methods=['POST'])
def transcribe_video():
    return video_resource.transcribe_video(request)

@video_bp.route('/uploads/video_transcription/frame_segment/<filename>', methods=['GET'])
def get_frame_image(filename):
    uploads_dir = os.path.join(os.getcwd(), "uploads/video_transcription/frame_segment/")
    return send_from_directory(uploads_dir, filename)
    
