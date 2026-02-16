from django.core.management.base import BaseCommand
from attendance.models import Question, QuestionFolder, Subject
from django.db.models import Count
from collections import defaultdict
import os


class Command(BaseCommand):
    help = 'Comprehensive check for duplicate questions and folders'

    def handle(self, *args, **options):
        self.stdout.write('=' * 80)
        self.stdout.write(self.style.WARNING('COMPREHENSIVE DUPLICATE CHECK'))
        self.stdout.write('=' * 80)
        
        # 1. Check for exact duplicates (same folder, same text)
        self.check_exact_duplicates()
        
        # 2. Check for duplicates across folders
        self.check_cross_folder_duplicates()
        
        # 3. Check for duplicate folders
        self.check_duplicate_folders()
        
        # 4. Check for duplicate images
        self.check_duplicate_images()

    def check_exact_duplicates(self):
        """Check for questions with exact same text in the same folder"""
        self.stdout.write('\n' + '=' * 80)
        self.stdout.write(self.style.HTTP_INFO('1. EXACT DUPLICATES (Same Folder, Same Text)'))
        self.stdout.write('=' * 80)
        
        duplicates = Question.objects.values('folder_id', 'question_text', 'subject_id').annotate(
            count=Count('id')
        ).filter(count__gt=1).order_by('-count')
        
        if duplicates.count() == 0:
            self.stdout.write(self.style.SUCCESS("✓ No exact duplicates found"))
            return
        
        self.stdout.write(f"\nFound {duplicates.count()} groups of exact duplicates:\n")
        
        for idx, dup in enumerate(duplicates, 1):
            folder_id = dup['folder_id']
            question_text = dup['question_text']
            count = dup['count']
            
            folder_info = self.get_folder_info(folder_id, dup['subject_id'])
            self.stdout.write(f"{idx}. {folder_info}")
            self.stdout.write(f"   Text: {question_text[:80]}...")
            self.stdout.write(f"   Copies: {self.style.WARNING(str(count))}")
            
            # Show IDs
            questions = Question.objects.filter(
                folder_id=folder_id,
                question_text=question_text,
                subject_id=dup['subject_id']
            ).order_by('created_at')
            
            for q in questions:
                img_info = f" | Image: {q.image.name}" if q.image else ""
                self.stdout.write(f"     - ID {q.id} (created {q.created_at}){img_info}")

    def check_cross_folder_duplicates(self):
        """Check for questions with same text across different folders"""
        self.stdout.write('\n' + '=' * 80)
        self.stdout.write(self.style.HTTP_INFO('2. CROSS-FOLDER DUPLICATES (Same Text, Different Folders)'))
        self.stdout.write('=' * 80)
        
        # Group by subject and question text
        duplicates = Question.objects.values('subject_id', 'question_text').annotate(
            folder_count=Count('folder_id', distinct=True),
            total_count=Count('id')
        ).filter(folder_count__gt=1).order_by('-total_count')
        
        if duplicates.count() == 0:
            self.stdout.write(self.style.SUCCESS("✓ No cross-folder duplicates found"))
            return
        
        self.stdout.write(f"\nFound {duplicates.count()} questions duplicated across folders:\n")
        
        for idx, dup in enumerate(duplicates, 1):
            subject_id = dup['subject_id']
            question_text = dup['question_text']
            
            try:
                subject = Subject.objects.get(id=subject_id)
                subject_code = subject.code
            except:
                subject_code = "Unknown"
            
            self.stdout.write(f"\n{idx}. Subject: {subject_code}")
            self.stdout.write(f"   Text: {question_text[:80]}...")
            self.stdout.write(f"   Appears in {dup['folder_count']} folders, {dup['total_count']} total copies")
            
            # Show all instances
            questions = Question.objects.filter(
                subject_id=subject_id,
                question_text=question_text
            ).select_related('folder').order_by('folder__name', 'created_at')
            
            for q in questions:
                folder_name = q.folder.name if q.folder else "No Folder"
                img_info = f" | Image: {q.image.name}" if q.image else ""
                self.stdout.write(f"     - ID {q.id} in [{folder_name}] (created {q.created_at}){img_info}")

    def check_duplicate_folders(self):
        """Check for folders with same name in same subject"""
        self.stdout.write('\n' + '=' * 80)
        self.stdout.write(self.style.HTTP_INFO('3. DUPLICATE FOLDERS (Same Name, Same Subject)'))
        self.stdout.write('=' * 80)
        
        duplicates = QuestionFolder.objects.values('subject_id', 'name').annotate(
            count=Count('id')
        ).filter(count__gt=1).order_by('-count')
        
        if duplicates.count() == 0:
            self.stdout.write(self.style.SUCCESS("✓ No duplicate folders found"))
            return
        
        self.stdout.write(f"\nFound {duplicates.count()} groups of duplicate folders:\n")
        
        for idx, dup in enumerate(duplicates, 1):
            subject_id = dup['subject_id']
            folder_name = dup['name']
            count = dup['count']
            
            try:
                subject = Subject.objects.get(id=subject_id)
                subject_code = subject.code
            except:
                subject_code = "Unknown"
            
            self.stdout.write(f"\n{idx}. Subject: {subject_code}")
            self.stdout.write(f"   Folder Name: {folder_name}")
            self.stdout.write(f"   Duplicate Count: {self.style.WARNING(str(count))}")
            
            # Show all instances
            folders = QuestionFolder.objects.filter(
                subject_id=subject_id,
                name=folder_name
            ).order_by('created_at')
            
            for f in folders:
                question_count = f.questions.count()
                self.stdout.write(f"     - ID {f.id} ({question_count} questions, created {f.created_at})")

    def check_duplicate_images(self):
        """Check for questions with duplicate images"""
        self.stdout.write('\n' + '=' * 80)
        self.stdout.write(self.style.HTTP_INFO('4. DUPLICATE IMAGES'))
        self.stdout.write('=' * 80)
        
        # Get all questions with images
        questions_with_images = Question.objects.exclude(image='').exclude(image__isnull=True)
        
        # Group by image path
        image_counts = defaultdict(list)
        for q in questions_with_images:
            if q.image:
                image_counts[q.image.name].append(q)
        
        # Find duplicates
        duplicate_images = {k: v for k, v in image_counts.items() if len(v) > 1}
        
        if not duplicate_images:
            self.stdout.write(self.style.SUCCESS("✓ No duplicate images found"))
            return
        
        self.stdout.write(f"\nFound {len(duplicate_images)} images used by multiple questions:\n")
        
        for idx, (image_name, questions) in enumerate(duplicate_images.items(), 1):
            self.stdout.write(f"\n{idx}. Image: {image_name}")
            self.stdout.write(f"   Used by {self.style.WARNING(str(len(questions)))} questions:")
            
            for q in questions:
                folder_info = self.get_folder_info(q.folder_id, q.subject_id)
                self.stdout.write(f"     - ID {q.id} in {folder_info}")
                self.stdout.write(f"       Text: {q.question_text[:60]}...")

    def get_folder_info(self, folder_id, subject_id):
        """Get folder and subject info as string"""
        if folder_id:
            try:
                folder = QuestionFolder.objects.get(id=folder_id)
                return f"{folder.subject.code} - {folder.name}"
            except QuestionFolder.DoesNotExist:
                return "Deleted Folder"
        else:
            try:
                subject = Subject.objects.get(id=subject_id)
                return f"{subject.code} - No Folder"
            except:
                return "Unknown - No Folder"
