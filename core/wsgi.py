import os
import sys
import logging

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')

# Get the base WSGI application
_django_application = get_wsgi_application()

# Configure logger for connection errors
logger = logging.getLogger('core.wsgi')


class BrokenPipeHandlingWSGI:
    """
    WSGI wrapper that handles broken pipe errors gracefully.
    
    Broken pipe errors occur when a client disconnects before the server
    finishes sending the response. This is normal behavior (users closing
    browsers, network timeouts, etc.) and shouldn't crash the server.
    
    This wrapper catches these errors and logs them without raising exceptions.
    """
    
    def __init__(self, wsgi_app):
        self.wsgi_app = wsgi_app
        self.error_count = 0
        self.suppressed_errors = {
            'BrokenPipeError': 0,
            'ConnectionResetError': 0,
            'ConnectionAbortedError': 0,
        }
    
    def __call__(self, environ, start_response):
        """Handle WSGI requests with connection error protection"""
        
        def _start_response(status, headers, exc_info=None):
            """Wrapper for start_response that handles broken pipes"""
            try:
                return start_response(status, headers, exc_info)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError) as e:
                # Client disconnected before we could send headers
                error_name = type(e).__name__
                self.suppressed_errors[error_name] = self.suppressed_errors.get(error_name, 0) + 1
                
                # Log at DEBUG level since this is expected behavior
                client_ip = environ.get('REMOTE_ADDR', 'unknown')
                path = environ.get('PATH_INFO', 'unknown')
                logger.debug(
                    f"{error_name} from {client_ip} on {path} "
                    f"(Total suppressed: {sum(self.suppressed_errors.values())})"
                )
                
                # Return a dummy write function that does nothing
                return lambda data: None
        
        try:
            # Call the actual WSGI application
            response = self.wsgi_app(environ, _start_response)
            
            # Wrap the response iterator to handle errors during streaming
            for chunk in response:
                try:
                    yield chunk
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError) as e:
                    # Client disconnected during response streaming
                    error_name = type(e).__name__
                    self.suppressed_errors[error_name] = self.suppressed_errors.get(error_name, 0) + 1
                    
                    client_ip = environ.get('REMOTE_ADDR', 'unknown')
                    path = environ.get('PATH_INFO', 'unknown')
                    logger.debug(
                        f"{error_name} during streaming from {client_ip} on {path} "
                        f"(Total suppressed: {sum(self.suppressed_errors.values())})"
                    )
                    
                    # Stop streaming
                    break
            
            # Close the response if it has a close method
            if hasattr(response, 'close'):
                try:
                    response.close()
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    # Ignore errors during cleanup
                    pass
        
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError) as e:
            # Connection error during initial processing
            error_name = type(e).__name__
            self.suppressed_errors[error_name] = self.suppressed_errors.get(error_name, 0) + 1
            
            client_ip = environ.get('REMOTE_ADDR', 'unknown')
            path = environ.get('PATH_INFO', 'unknown')
            logger.debug(
                f"{error_name} during initial processing from {client_ip} on {path} "
                f"(Total suppressed: {sum(self.suppressed_errors.values())})"
            )
            
            # Return empty response
            return []
        
        except Exception as e:
            # Log other exceptions normally (these should be visible)
            logger.error(f"Unexpected error in WSGI handler: {type(e).__name__}: {e}", exc_info=True)
            raise


# Wrap the Django application with broken pipe handling
application = BrokenPipeHandlingWSGI(_django_application)
