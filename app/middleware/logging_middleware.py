"""
Request logging middleware
"""
import time
import logging
import traceback
from anyio import EndOfStream
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware to log all incoming requests"""
    
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        
        # Log request
        logger.info(f"➡️  {request.method} {request.url.path}")
        if request.query_params:
            logger.info(f"   Query: {dict(request.query_params)}")
        
        # Process request
        try:
            response = await call_next(request)
            process_time = time.time() - start_time
            
            # Log response
            status_emoji = "✅" if response.status_code < 400 else "❌"
            logger.info(f"{status_emoji} {request.method} {request.url.path} - {response.status_code} ({process_time:.3f}s)")
            
            return response
        except Exception as e:
            traceback.print_exc()
            process_time = time.time() - start_time
            error_type = type(e).__name__
            logger.error(f"❌ {request.method} {request.url.path} - ERROR ({process_time:.3f}s): {error_type}")
            raise
