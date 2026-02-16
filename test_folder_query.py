import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from attendance.models import QuestionFolder, Question
from django.db.models import Count, Q

print("=" * 80)
print("FOLDER LIST VIEW QUERY TEST")
print("=" * 80)

# This is the exact query from the folder_list view
folders_qs = QuestionFolder.objects.select_related('subject', 'created_by').annotate(
    question_count=Count('questions', filter=Q(questions__is_active=True)),
)

for folder in folders_qs.order_by('subject__code', 'name'):
    print(f"\n{folder.name} ({folder.subject.code})")
    print(f"  Annotated question_count: {folder.question_count}")
    print(f"  Direct count (active): {folder.questions.filter(is_active=True).count()}")
    print(f"  Direct count (all): {folder.questions.count()}")
