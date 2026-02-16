import os
import django
import sys

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

# Clear any cached modules
if 'attendance.models' in sys.modules:
    del sys.modules['attendance.models']

from attendance.models import QuestionFolder
from django.db.models import Count, Q

print("=" * 80)
print("TESTING ACTUAL FOLDER_LIST VIEW QUERY WITH DISTINCT=TRUE")
print("=" * 80)

# Exact query from folder_list view with distinct=True
folders_qs = QuestionFolder.objects.select_related('subject', 'created_by').annotate(
    question_count=Count('questions', filter=Q(questions__is_active=True), distinct=True),
    student_count=Count(
        'attempts__student',
        filter=Q(
            attempts__attempt_count__gt=0,
            attempts__total_questions_answered__gt=0
        ),
        distinct=True
    )
)

folders = folders_qs.order_by('subject__code', 'name')

print(f"\nTotal folders: {folders.count()}\n")

for folder in folders:
    print(f"Folder: {folder.name} ({folder.subject.code})")
    print(f"  - question_count (annotated): {folder.question_count}")
    print(f"  - student_count (annotated): {folder.student_count}")
    print(f"  - is_active: {folder.is_active}")
    print(f"  - Direct query (active): {folder.questions.filter(is_active=True).count()}")
    print()

# Also check the raw SQL
print("=" * 80)
print("RAW SQL QUERY:")
print("=" * 80)
print(folders.query)
