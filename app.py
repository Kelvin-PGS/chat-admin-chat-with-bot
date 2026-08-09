"""
WhatsApp Admin Chatbot - Main Application Entry Point
Flask + Google Gemini API Integration
"""

import logging
from flask import Flask
from config import Config
from routes.webhook import webhook_bp
from routes.admin import admin_bp
from utils.logger import setup_logger

def create_app(config_class=Config):
    """Application factory pattern."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Setup logging
    setup_logger(app)

    # Register blueprints
    app.register_blueprint(webhook_bp, url_prefix='/webhook')
    app.register_blueprint(admin_bp, url_prefix='/admin')

    @app.route('/health', methods=['GET'])
    def health_check():
        return {'status': 'ok', 'message': 'WhatsApp Chatbot is running'}, 200

    logging.info("WhatsApp Chatbot application initialized successfully")
    return app


if __name__ == '__main__':
    app = create_app()
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=Config.DEBUG
    )
