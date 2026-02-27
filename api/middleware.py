# api/middleware.py
from flask import request, g
from functools import wraps
import time
import logging

logger = logging.getLogger(__name__)

# Simple before request handler (not a decorator)
def timing_middleware():
    """Simple function to start timing before request"""
    g.start_time = time.time()

# Simple after request handler
def after_request_middleware(response):
    """Add processing time header to response"""
    if hasattr(g, 'start_time'):
        duration = time.time() - g.start_time
        response.headers['X-Processing-Time'] = str(round(duration, 3))
        logger.info(f"Request to {request.path} took {duration:.3f}s")
    return response

# Decorator for route-specific timing (if needed)
def timing_decorator(f):
    """Decorator to time specific routes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        start = time.time()
        result = f(*args, **kwargs)
        duration = time.time() - start
        
        # Add header if response is tuple
        if isinstance(result, tuple) and len(result) == 2:
            response, status_code = result
            if hasattr(response, 'headers'):
                response.headers['X-Processing-Time'] = str(round(duration, 3))
        elif hasattr(result, 'headers'):
            result.headers['X-Processing-Time'] = str(round(duration, 3))
            
        logger.info(f"Route {request.path} took {duration:.3f}s")
        return result
    return decorated_function

# Error handler
def handle_error(error):
    """Global error handler"""
    logger.error(f"Error: {str(error)}")
    return {"error": str(error)}, 500
