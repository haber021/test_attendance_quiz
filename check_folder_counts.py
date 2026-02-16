import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from attendance.models import Question, QuestionFolder

print("=" * 80)
print("FOLDER QUESTION COUNTS")
print("=" * 80)

folders = QuestionFolder.objects.all()
for folder in folders:
    total_qs = folder.questions.count()
    active_qs = folder.questions.filter(is_active=True).count()
    print(f"\n{folder.name} ({folder.subject.code})")
    print(f"  Total questions: {total_qs}")
    print(f"  Active questions: {active_qs}")
    
    # List each question
    for q in folder.questions.all()[:15]:
        status = "✓" if q.is_active else "✗"
        print(f"    {status} Q{q.id}: {q.question_text[:60]}")

print("\n" + "=" * 80)
print("QUESTIONS WITHOUT FOLDERS")
print("=" * 80)
orphan_questions = Question.objects.filter(folder__isnull=True)
print(f"Count: {orphan_questions.count()}")
for q in orphan_questions[:10]:
    status = "✓" if q.is_active else "✗"
    print(f"  {status} Q{q.id}: {q.question_text[:60]}")

print("\n" + "=" * 80)
print("ALL QUESTIONS SUMMARY")
print("=" * 80)
print(f"Total questions in DB: {Question.objects.count()}")
print(f"Active questions: {Question.objects.filter(is_active=True).count()}")
print(f"Questions with folders: {Question.objects.filter(folder__isnull=False).count()}")
print(f"Questions without folders: {Question.objects.filter(folder__isnull=True).count()}")
