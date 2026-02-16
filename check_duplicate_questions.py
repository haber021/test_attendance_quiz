"""
Script to check for duplicate questions in the database
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'attendance_monitor.settings')
django.setup()

from attendance.models import Question, QuestionFolder
from django.db.models import Count
from collections import defaultdict

def check_duplicates():
    print("=" * 80)
    print("CHECKING FOR DUPLICATE QUESTIONS")
    print("=" * 80)
    
    # Check for duplicate questions by text within the same folder
    duplicates = Question.objects.values('folder_id', 'question_text', 'subject_id').annotate(
        count=Count('id')
    ).filter(count__gt=1).order_by('-count')
    
    print(f"\nFound {duplicates.count()} groups of duplicate questions\n")
    
    if duplicates.count() == 0:
        print("No duplicate questions found!")
        return
    
    total_duplicates = 0
    for idx, dup in enumerate(duplicates, 1):
        folder_id = dup['folder_id']
        subject_id = dup['subject_id']
        question_text = dup['question_text']
        count = dup['count']
        
        total_duplicates += (count - 1)  # The extras beyond the first one
        
        # Get folder info
        if folder_id:
            folder = QuestionFolder.objects.get(id=folder_id)
            folder_name = folder.name
            subject_code = folder.subject.code
        else:
            folder_name = "No Folder"
            from attendance.models import Subject
            try:
                subject = Subject.objects.get(id=subject_id)
                subject_code = subject.code
            except:
                subject_code = "Unknown"
        
        print(f"{idx}. Subject: {subject_code} | Folder: {folder_name}")
        print(f"   Question: {question_text[:80]}...")
        print(f"   Duplicate Count: {count} copies")
        
        # Get the actual question IDs
        actual_questions = Question.objects.filter(
            folder_id=folder_id,
            question_text=question_text,
            subject_id=subject_id
        ).values_list('id', 'created_at')
        
        print(f"   Question IDs: {[q[0] for q in actual_questions]}")
        print()
    
    print(f"\nTotal duplicate questions to remove: {total_duplicates}")
    print(f"(Keeping 1 copy of each question, removing {total_duplicates} extras)")
    
    # Check for questions with images that are duplicated
    print("\n" + "=" * 80)
    print("CHECKING FOR DUPLICATE QUESTIONS WITH IMAGES")
    print("=" * 80)
    
    questions_with_images = Question.objects.exclude(image='').exclude(image__isnull=True)
    print(f"\nTotal questions with images: {questions_with_images.count()}")
    
    # Group by folder and question text
    image_duplicates = questions_with_images.values('folder_id', 'question_text').annotate(
        count=Count('id')
    ).filter(count__gt=1)
    
    print(f"Duplicate questions with images: {image_duplicates.count()} groups\n")
    
    for idx, dup in enumerate(image_duplicates, 1):
        folder_id = dup['folder_id']
        question_text = dup['question_text']
        count = dup['count']
        
        if folder_id:
            folder = QuestionFolder.objects.get(id=folder_id)
            folder_name = folder.name
            subject_code = folder.subject.code
        else:
            folder_name = "No Folder"
        
        print(f"{idx}. Subject: {subject_code} | Folder: {folder_name}")
        print(f"   Question: {question_text[:80]}...")
        print(f"   Duplicate Count: {count} copies (with images)")
        
        # Get the image paths
        img_questions = Question.objects.filter(
            folder_id=folder_id,
            question_text=question_text
        ).exclude(image='').exclude(image__isnull=True)
        
        for q in img_questions:
            print(f"   - ID {q.id}: {q.image.name if q.image else 'No image'}")
        print()

if __name__ == '__main__':
    check_duplicates()
