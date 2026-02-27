# app.py
from flask import Flask, jsonify, render_template
from flask_cors import CORS
from config.settings import Config
from api.routes import api_bp
from api.middleware import timing_middleware, after_request_middleware, handle_error
from utils.logger import logger
import os
import webbrowser
from threading import Timer

def create_app():
    """Application factory"""
    app = Flask(__name__)

    # Configure
    app.config.from_object(Config)

    # Enable CORS
    CORS(app)

    # Register blueprints
    app.register_blueprint(api_bp, url_prefix='/api/v1')

    # Register middleware
    app.before_request(timing_middleware)
    app.after_request(after_request_middleware)

    # Register error handler
    app.register_error_handler(Exception, handle_error)

    # Root endpoint
    @app.route('/')
    def root():
        return jsonify({
            "service": "Kafka Graph RAG System",
            "version": "1.0.0",
            "endpoints": {
                "health": "/api/v1/health",
                "query": "/api/v1/query",
                "metrics": "/api/v1/metrics/recent",
                "anomalies": "/api/v1/metrics/anomalies",
                "cluster": "/api/v1/cluster/summary"
            },
            "docs": "POST to /api/v1/query with JSON: {'question': 'your query'}"
        })

    # Dashboard route
    @app.route('/dashboard')
    def dashboard():
        return render_template('test.html')

    # Test page route (alternative)
    @app.route('/test')
    def test():
        return render_template('test.html')

    logger.info("Kafka Graph RAG application initialized")
    logger.info(f"API URL: http://{Config.FLASK_HOST}:{Config.FLASK_PORT}/api/v1")
    logger.info(f"Dashboard: http://{Config.FLASK_HOST}:{Config.FLASK_PORT}/dashboard")
    
    return app

# Create the application instance - THIS IS THE KEY FIX
app = create_app()

if __name__ == '__main__':
    # Open browser automatically after 1.5 seconds (only in debug mode)
    if Config.DEBUG:
        Timer(1.5, lambda: webbrowser.open(f"http://{Config.FLASK_HOST}:{Config.FLASK_PORT}/dashboard")).start()
    
    # Run the application
    app.run(
        host=Config.FLASK_HOST,
        port=Config.FLASK_PORT,
        debug=Config.DEBUG
    )
