import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from attendance.models import Question

# Find questions with no folder
questions_no_folder = Question.objects.filter(folder__isnull=True)
count = questions_no_folder.count()

print(f"Found {count} questions with no folder assigned.")

if count > 0:
    questions_no_folder.delete()
    print(f"✓ Successfully deleted {count} questions with no folder.")
else:
    print("No questions to delete.")
