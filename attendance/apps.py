from django.apps import AppConfig

class AttendanceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'attendance'

    def ready(self):
        """
        Called when the app is ready.
        - Imports signal handlers
        """
        import attendance.signals  # noqa
