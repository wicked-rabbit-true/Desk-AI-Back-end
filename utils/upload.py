from flask import jsonify
from werkzeug.utils import secure_filename
import os
import uuid
from unidecode import unidecode

def allowed_file(filename: str, allowed_extensions: list[str]) -> bool:
    """Check if the file has one of the allowed extensions."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions

def upload_file(uploads_dir, file, allowed_extensions: list[str]):
    
    file_name = file.filename
    
    # Check if a file was selected
    if file_name == '':
        return jsonify({'message': 'No file selected'}), 400
    
    if file and allowed_file(file_name, allowed_extensions):

        ascii_filename = unidecode(file_name)
        secure_name = secure_filename(ascii_filename)
        
        if '.' not in secure_name:
            return jsonify({'message': 'Invalid file name or missing extension'}), 400
        file_extension = secure_name.rsplit('.', 1)[1].lower()
        uu_id = uuid.uuid4().hex
        new_file_name = f"{uu_id}.{file_extension}"
        file_path = os.path.join(uploads_dir, new_file_name)
        
        file.save(file_path)

        return jsonify({
            'message': 'File successfully uploaded',
            'changed_file_name': new_file_name,
            'file_name': file_name
        }), 200

    else:
        return jsonify({'message': 'Invalid file type'}), 400
