"""
Django management command to remove duplicate questions
Usage: python manage.py shell < fix_duplicates_command.py
"""
from attendance.models import Question, QuestionFolder
from django.db.models import Count
import os

print("=" * 80)
print("REMOVING DUPLICATE QUESTIONS")
print("=" * 80)

# Find duplicate questions
duplicates = Question.objects.values('folder_id', 'question_text', 'subject_id').annotate(
    count=Count('id')
).filter(count__gt=1).order_by('-count')

print(f"\nFound {duplicates.count()} groups of duplicate questions\n")

if duplicates.count() == 0:
    print("No duplicate questions found!")
else:
    total_deleted = 0
    total_groups = 0
    
    for idx, dup in enumerate(duplicates, 1):
        folder_id = dup['folder_id']
        subject_id = dup['subject_id']
        question_text = dup['question_text']
        count = dup['count']
        
        total_groups += 1
        
        # Get folder info
        if folder_id:
            try:
                folder = QuestionFolder.objects.get(id=folder_id)
                folder_name = folder.name
                subject_code = folder.subject.code
            except QuestionFolder.DoesNotExist:
                folder_name = "Deleted Folder"
                subject_code = "Unknown"
        else:
            folder_name = "No Folder"
            from attendance.models import Subject
            try:
                subject = Subject.objects.get(id=subject_id)
                subject_code = subject.code
            except:
                subject_code = "Unknown"
        
        print(f"\n{idx}. Subject: {subject_code} | Folder: {folder_name}")
        print(f"   Question: {question_text[:80]}...")
        print(f"   Found {count} copies")
        
        # Get all questions with this exact match, ordered by creation date (oldest first)
        duplicate_questions = Question.objects.filter(
            folder_id=folder_id,
            question_text=question_text,
            subject_id=subject_id
        ).order_by('created_at', 'id')
        
        # Keep the first (oldest) question, delete the rest
        questions_to_delete = list(duplicate_questions[1:])  # Skip the first one
        
        if questions_to_delete:
            print(f"   Keeping: Question ID {duplicate_questions[0].id} (created {duplicate_questions[0].created_at})")
            if duplicate_questions[0].image:
                print(f"            Image: {duplicate_questions[0].image.name}")
            
            print(f"   Deleting {len(questions_to_delete)} duplicate(s):")
            
            for q in questions_to_delete:
                total_deleted += 1
                print(f"     - ID {q.id} (created {q.created_at})", end="")
                if q.image:
                    print(f" | Image: {q.image.name}")
                    # Delete associated image file if it exists
                    try:
                        if hasattr(q.image, 'path') and os.path.exists(q.image.path):
                            os.remove(q.image.path)
                            print(f"       ✓ Deleted image file")
                    except Exception as e:
                        print(f"       ✗ Error deleting image: {e}")
                else:
                    print()
                
                # Delete the duplicate question
                q.delete()
                print(f"       ✓ Deleted question ID {q.id}")
    
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print(f"Groups of duplicates found: {total_groups}")
    print(f"Total questions deleted: {total_deleted}")
    print("\n✓ Duplicate questions have been removed!")
    print("✓ Database cleaned successfully!")
