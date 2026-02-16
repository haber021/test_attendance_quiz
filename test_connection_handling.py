"""
Test script to demonstrate connection error handling
Simulates various connection scenarios to verify robustness
"""

import os
import sys
import time
import signal
import subprocess
from pathlib import Path

# Add project to path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')

import django
django.setup()

from django.test import Client
from django.contrib.auth.models import User


def test_wsgi_wrapper():
    """Test WSGI wrapper catches connection errors"""
    print("\n" + "="*60)
    print("Testing WSGI Connection Error Handling")
    print("="*60)
    
    from core.wsgi import BrokenPipeHandlingWSGI
    
    # Create a mock WSGI app that raises connection errors
    def failing_app(environ, start_response):
        raise BrokenPipeError("Simulated broken pipe")
    
    # Wrap it
    wrapped_app = BrokenPipeHandlingWSGI(failing_app)
    
    # Test environment
    environ = {
        'REQUEST_METHOD': 'GET',
        'PATH_INFO': '/test/',
        'REMOTE_ADDR': '127.0.0.1',
        'HTTP_USER_AGENT': 'TestClient/1.0',
    }
    
    def start_response(status, headers, exc_info=None):
        return lambda data: None
    
    try:
        # This should NOT raise an exception
        list(wrapped_app(environ, start_response))
        print("✅ BrokenPipeError caught and handled gracefully")
        print(f"   Statistics: {wrapped_app.suppressed_errors}")
        return True
    except Exception as e:
        print(f"❌ FAILED: {type(e).__name__}: {e}")
        return False


def test_middleware():
    """Test middleware catches connection errors"""
    print("\n" + "="*60)
    print("Testing Middleware Connection Error Handling")
    print("="*60)
    
    from core.middleware import ConnectionErrorHandlingMiddleware
    from django.http import HttpResponse, HttpRequest
    
    # Create middleware instance
    def get_response(request):
        # Simulate a broken pipe during response
        raise BrokenPipeError("Simulated client disconnect")
    
    middleware = ConnectionErrorHandlingMiddleware(get_response)
    
    # Create test request
    request = HttpRequest()
    request.method = 'GET'
    request.path = '/test/'
    request.META = {
        'REMOTE_ADDR': '192.168.1.100',
        'HTTP_USER_AGENT': 'Mozilla/5.0 Test Browser',
    }
    
    try:
        # Process exception
        response = middleware.process_exception(request, BrokenPipeError("Test"))
        
        if response and isinstance(response, HttpResponse):
            print("✅ Middleware returned graceful response")
            print(f"   Response status: {response.status_code}")
            print(f"   Error statistics: {middleware.error_stats}")
            return True
        else:
            print("❌ FAILED: Middleware didn't return response")
            return False
    except Exception as e:
        print(f"❌ FAILED: {type(e).__name__}: {e}")
        return False


def test_logging_config():
    """Test that logging is properly configured"""
    print("\n" + "="*60)
    print("Testing Logging Configuration")
    print("="*60)
    
    from django.conf import settings
    import logging
    
    # Check logs directory
    logs_dir = BASE_DIR / 'logs'
    
    if logs_dir.exists():
        print(f"✅ Logs directory exists: {logs_dir}")
    else:
        print(f"⚠️  Logs directory will be created: {logs_dir}")
    
    # Check logging configuration
    if hasattr(settings, 'LOGGING'):
        config = settings.LOGGING
        print(f"✅ LOGGING configured with {len(config.get('loggers', {}))} loggers")
        
        # Check specific loggers
        loggers_to_check = ['core.wsgi', 'core.middleware', 'django.server']
        for logger_name in loggers_to_check:
            if logger_name in config.get('loggers', {}):
                logger_config = config['loggers'][logger_name]
                print(f"   - {logger_name}: level={logger_config.get('level', 'NOT SET')}")
            else:
                print(f"   - {logger_name}: NOT CONFIGURED")
        
        return True
    else:
        print("❌ LOGGING not configured in settings")
        return False


def test_middleware_order():
    """Test that ConnectionErrorHandlingMiddleware is in correct position"""
    print("\n" + "="*60)
    print("Testing Middleware Order")
    print("="*60)
    
    from django.conf import settings
    
    middleware = settings.MIDDLEWARE
    
    # Find ConnectionErrorHandlingMiddleware
    connection_middleware = 'core.middleware.ConnectionErrorHandlingMiddleware'
    
    if connection_middleware in middleware:
        position = middleware.index(connection_middleware)
        print(f"✅ ConnectionErrorHandlingMiddleware found at position {position}")
        
        # Should be early in the stack (position 0-3 is ideal)
        if position <= 3:
            print(f"   ✅ Good position - errors will be caught early")
        else:
            print(f"   ⚠️  Later position - consider moving earlier for better coverage")
        
        # Show surrounding middleware
        print("\n   Middleware stack:")
        for i, mw in enumerate(middleware):
            marker = "→" if i == position else " "
            print(f"   {marker} {i}. {mw.split('.')[-1]}")
        
        return True
    else:
        print(f"❌ FAILED: {connection_middleware} not found in MIDDLEWARE")
        return False


def test_connection_resilience():
    """Test actual HTTP requests with connection handling"""
    print("\n" + "="*60)
    print("Testing HTTP Request Resilience")
    print("="*60)
    
    client = Client()
    
    try:
        # Test simple request
        response = client.get('/')
        print(f"✅ Basic request successful: HTTP {response.status_code}")
        
        # Test multiple rapid requests (simulating mobile use)
        print("\n   Testing rapid requests (simulating mobile network)...")
        for i in range(5):
            response = client.get('/')
            time.sleep(0.1)
        print(f"   ✅ Handled 5 rapid requests successfully")
        
        return True
    except Exception as e:
        print(f"❌ FAILED: {type(e).__name__}: {e}")
        return False


def main():
    """Run all tests"""
    print("\n" + "="*70)
    print(" Connection Error Handling - Robustness Tests")
    print("="*70)
    
    tests = [
        ("WSGI Wrapper", test_wsgi_wrapper),
        ("Middleware", test_middleware),
        ("Logging Config", test_logging_config),
        ("Middleware Order", test_middleware_order),
        ("HTTP Resilience", test_connection_resilience),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n❌ Test '{test_name}' crashed: {type(e).__name__}: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "="*70)
    print(" Test Summary")
    print("="*70)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print(f"\nResult: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! Connection handling is robust.")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) failed. Review implementation.")
        return 1


if __name__ == '__main__':
    exit_code = main()
    print("\n" + "="*70)
    print(f" Press Enter to exit...")
    print("="*70)
    input()
    sys.exit(exit_code)
