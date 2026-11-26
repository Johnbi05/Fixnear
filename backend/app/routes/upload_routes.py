import os
from flask import Blueprint, send_from_directory, current_app, abort

upload_bp = Blueprint('uploads', __name__, url_prefix='/api/uploads')

@upload_bp.route('/<path:filename>', methods=['GET'])
def serve_upload(filename):
    """
    Secure file serving endpoint for evidence images.
    Prevents path traversal vulnerabilities using safe directory checking.
    """
    upload_folder = current_app.config.get('UPLOAD_FOLDER')
    safe_target = os.path.abspath(os.path.join(upload_folder, filename))

    # Verify that resolved path stays strictly within UPLOAD_FOLDER
    if not safe_target.startswith(os.path.abspath(upload_folder)):
        abort(403)

    directory = os.path.dirname(safe_target)
    base_file = os.path.basename(safe_target)

    if not os.path.exists(safe_target):
        abort(404)

    return send_from_directory(directory, base_file)

