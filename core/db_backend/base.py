"""
Custom SQLite database backend with WAL mode and optimizations
"""
from django.db.backends.sqlite3 import base


class DatabaseWrapper(base.DatabaseWrapper):
    """
    Custom SQLite wrapper that enables WAL mode and performance optimizations
    """
    
    def get_new_connection(self, conn_params):
        """Override to set WAL mode and optimizations after connection"""
        conn = super().get_new_connection(conn_params)
        
        # Enable WAL mode for better concurrent access
        conn.execute('PRAGMA journal_mode=WAL;')
        
        # Set synchronous mode for balance between speed and safety
        conn.execute('PRAGMA synchronous=NORMAL;')
        
        # Set busy timeout to 60 seconds (60000ms) - helps with concurrent writes
        conn.execute('PRAGMA busy_timeout=60000;')
        
        # Additional performance optimizations
        conn.execute('PRAGMA cache_size=-64000;')  # 64MB cache
        conn.execute('PRAGMA temp_store=MEMORY;')  # Store temp tables in memory
        
        # WAL checkpoint settings for better performance
        conn.execute('PRAGMA wal_autocheckpoint=1000;')  # Checkpoint every 1000 pages
        
        return conn
