import os
from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from app.models.db import close_db
from app.middleware.auth import is_token_revoked
from config import Config

jwt = JWTManager()

def create_app(config_class=Config):
    """Flask application factory."""
    frontend_dist = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'frontend', 'dist'))
    app = Flask(__name__, static_folder=frontend_dist if os.path.exists(frontend_dist) else None, static_url_path='')
    app.config.from_object(config_class)

    # Ensure upload directories exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'complaints'), exist_ok=True)
    os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'resolutions'), exist_ok=True)

    # Initialize CORS
    CORS(app, resources={r"/api/*": {"origins": app.config.get('CORS_ORIGINS', '*')}}, supports_credentials=True)

    # Initialize JWT
    jwt.init_app(app)

    # JWT Token Revocation Checker
    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(jwt_header, jwt_payload):
        with app.app_context():
            return is_token_revoked(jwt_header, jwt_payload)

    @jwt.revoked_token_loader
    def revoked_token_response(jwt_header, jwt_payload):
        return jsonify({
            'success': False,
            'message': 'Token has been revoked. Please log in again.'
        }), 401

    @jwt.expired_token_loader
    def expired_token_response(jwt_header, jwt_payload):
        return jsonify({
            'success': False,
            'message': 'Session expired. Please log in again.'
        }), 401

    @jwt.invalid_token_loader
    def invalid_token_response(error_message):
        return jsonify({
            'success': False,
            'message': 'Invalid token signature or formatting.'
        }), 401

    @jwt.unauthorized_loader
    def missing_token_response(error_message):
        return jsonify({
            'success': False,
            'message': 'Authorization header with Bearer token is required.'
        }), 401

    # Database connection teardown
    app.teardown_appcontext(close_db)

    # Register Blueprints
    from app.routes.auth_routes import auth_bp
    from app.routes.complaint_routes import complaint_bp
    from app.routes.admin_routes import admin_bp
    from app.routes.staff_routes import staff_bp
    from app.routes.notification_routes import notification_bp
    from app.routes.upload_routes import upload_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(complaint_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(staff_bp)
    app.register_blueprint(notification_bp)
    app.register_blueprint(upload_bp)

    @app.route('/api/public/track/<path:code>', methods=['GET'])
    def public_track_alias(code):
        from app.routes.complaint_routes import public_track_complaint
        return public_track_complaint(code)

    @app.route('/api/health', methods=['GET'])
    def health_check():
        return jsonify({
            'status': 'healthy',
            'application': 'FixNear Backend API',
            'version': '1.0.0',
            'database': app.config.get('DATABASE_TYPE')
        })

    # Serve built React frontend single page app
    @app.route('/', defaults={'path': ''})
    @app.route('/<path:path>')
    def serve_frontend(path):
        if path.startswith('api'):
            return jsonify({
                'success': False,
                'message': 'API endpoint not found.'
            }), 404

        if frontend_dist and os.path.exists(os.path.join(frontend_dist, path)) and path != '':
            return send_from_directory(frontend_dist, path)

        if frontend_dist and os.path.exists(os.path.join(frontend_dist, 'index.html')):
            return send_from_directory(frontend_dist, 'index.html')

        return jsonify({
            'message': 'FixNear Backend running. Frontend build not found in frontend/dist. Run npm run dev in frontend/ or build frontend.'
        })

    # Global 500 handler
    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({
            'success': False,
            'message': 'An internal server error occurred.'
        }), 500

    return app

