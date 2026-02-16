"""
Script to remove duplicate questions from the database
Keeps the oldest copy of each question and removes duplicates
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'attendance_monitor.settings')
django.setup()

from attendance.models import Question, QuestionFolder
from django.db.models import Count, Min
from collections import defaultdict

def remove_duplicates(dry_run=True):
    """
    Remove duplicate questions from the database.
    
    Args:
        dry_run: If True, only show what would be deleted without actually deleting
    """
    print("=" * 80)
    print("REMOVING DUPLICATE QUESTIONS")
    print("=" * 80)
    print(f"Mode: {'DRY RUN (no changes will be made)' if dry_run else 'LIVE (will delete duplicates)'}")
    print("=" * 80)
    
    # Find duplicate questions by text within the same folder
    duplicates = Question.objects.values('folder_id', 'question_text', 'subject_id').annotate(
        count=Count('id')
    ).filter(count__gt=1).order_by('-count')
    
    print(f"\nFound {duplicates.count()} groups of duplicate questions\n")
    
    if duplicates.count() == 0:
        print("No duplicate questions found!")
        return
    
    total_to_delete = 0
    total_groups = 0
    images_to_delete = []
    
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
                total_to_delete += 1
                print(f"     - ID {q.id} (created {q.created_at})", end="")
                if q.image:
                    print(f" | Image: {q.image.name}")
                    images_to_delete.append((q.id, q.image.path if hasattr(q.image, 'path') else str(q.image)))
                else:
                    print()
                
                # Delete the duplicate question
                if not dry_run:
                    # Delete associated image file if it exists
                    if q.image:
                        try:
                            if os.path.exists(q.image.path):
                                os.remove(q.image.path)
                                print(f"       ✓ Deleted image file: {q.image.path}")
                        except Exception as e:
                            print(f"       ✗ Error deleting image: {e}")
                    
                    q.delete()
                    print(f"       ✓ Deleted question ID {q.id}")
    
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print(f"Groups of duplicates found: {total_groups}")
    print(f"Total questions to delete: {total_to_delete}")
    print(f"Images to delete: {len(images_to_delete)}")
    
    if dry_run:
        print("\n⚠️  This was a DRY RUN - no changes were made!")
        print("Run with dry_run=False to actually delete the duplicates.")
    else:
        print("\n✓ Duplicate questions have been removed!")
        print("✓ Database cleaned successfully!")
    
    return total_to_delete

if __name__ == '__main__':
    import sys
    
    # First, run in dry-run mode to show what would be deleted
    print("\n🔍 STEP 1: Checking for duplicates (dry run)...\n")
    count = remove_duplicates(dry_run=True)
    
    if count > 0:
        print("\n" + "=" * 80)
        response = input(f"\n⚠️  Found {count} duplicate questions to delete. Proceed? (yes/no): ")
        
        if response.lower() in ['yes', 'y']:
            print("\n🗑️  STEP 2: Removing duplicates...\n")
            remove_duplicates(dry_run=False)
        else:
            print("\n❌ Cancelled. No changes were made.")
    else:
        print("\n✓ No duplicates found. Database is clean!")
