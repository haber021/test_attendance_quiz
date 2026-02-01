"""
Cleanup script for expired quiz review sessions

This management command can be run periodically (e.g., via cron job)
to clean up expired review sessions from the database.

Usage:
    python manage.py cleanup_expired_review_sessions
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from attendance.models import QuizReviewSession


class Command(BaseCommand):
    help = 'Delete expired quiz review sessions from the database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be deleted without actually deleting',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        
        # Find expired sessions
        expired_sessions = QuizReviewSession.objects.filter(
            expires_at__lt=timezone.now()
        )
        
        count = expired_sessions.count()
        
        if count == 0:
            self.stdout.write(self.style.SUCCESS('No expired review sessions found'))
            return
        
        if dry_run:
            self.stdout.write(
                self.style.WARNING(f'[DRY RUN] Would delete {count} expired session(s)')
            )
            for session in expired_sessions[:10]:  # Show first 10
                self.stdout.write(
                    f'  - {session.student.name} | {session.subject.code} | '
                    f'Expired: {session.expires_at}'
                )
            if count > 10:
                self.stdout.write(f'  ... and {count - 10} more')
        else:
            # Delete expired sessions
            deleted_count, _ = expired_sessions.delete()
            self.stdout.write(
                self.style.SUCCESS(f'Successfully deleted {deleted_count} expired session(s)')
            )
