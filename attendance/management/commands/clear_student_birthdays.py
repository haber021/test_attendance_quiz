from django.core.management.base import BaseCommand
from attendance.models import Student


class Command(BaseCommand):
    help = 'Clear all student birthdays to prompt them to fill in their date of birth during login'

    def add_arguments(self, parser):
        parser.add_argument(
            '--confirm',
            action='store_true',
            help='Confirm the action to clear all birthdays',
        )

    def handle(self, *args, **options):
        if not options['confirm']:
            self.stdout.write(
                self.style.WARNING(
                    'WARNING: This will clear all student birthday data.\n'
                    'Students will be prompted to provide their birthdays on next login.\n\n'
                    'To proceed, run: python manage.py clear_student_birthdays --confirm'
                )
            )
            return

        # Count students with birthdays before clearing
        count_before = Student.objects.exclude(birthday__isnull=True).count()

        if count_before == 0:
            self.stdout.write(self.style.SUCCESS('No birthdays to clear. All students already have empty birthday fields.'))
            return

        # Clear all birthdays
        Student.objects.all().update(birthday=None)

        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully cleared {count_before} student birthday records.\n'
                f'Students will now be prompted to provide their birthdays when they log in.'
            )
        )
