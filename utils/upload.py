from flask import jsonify
from werkzeug.utils import secure_filename
import os

ALLOWED_EXTENSIONS = {'mp3', 'mp4', 'avi'}

def allowed_file(filename: str) -> bool:
    """Check if the file has one of the allowed extensions."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def upload_file(request):

    uploads_dir = os.path.join(os.getcwd(), "uploads")
    
    # Check if the request contains the file part
    if 'file' not in request.files:
        return jsonify({'message': 'No file part in the request'}), 400
    
    file = request.files.get('file')
    file_name = file.filename
    
    # Check if a file was selected
    if file_name == '':
        return jsonify({'message': 'No file selected'}), 400
    
    if file and allowed_file(file_name):
        filename = secure_filename(file_name)
        
        file_path = os.path.join(uploads_dir, filename)
        file.save(file_path)

        return jsonify({
            'message': 'File successfully uploaded',
            'file_name': file_name
        }), 200

    else:
        return jsonify({'message': 'Invalid file type'}), 400