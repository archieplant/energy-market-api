from flask import Flask
from flask_cors import CORS

from config.settings import settings
from utils.logging_config import setup_logging
from api.routes import register_routes

# Setup logging
logger = setup_logging()

def create_app():
    """Application factory pattern"""
    app = Flask(__name__)
    CORS(app)
    
    # Register all routes
    register_routes(app)
    
    logger.info("Energy Market API initialized successfully")
    return app

app = create_app()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=settings.PORT, debug=settings.DEBUG)