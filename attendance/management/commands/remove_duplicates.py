from django.core.management.base import BaseCommand
from attendance.models import Question, QuestionFolder
from django.db.models import Count
import os


class Command(BaseCommand):
    help = 'Remove duplicate questions from the database, keeping only one copy of each'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be deleted without actually deleting',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        
        self.stdout.write('=' * 80)
        self.stdout.write(self.style.WARNING('REMOVING DUPLICATE QUESTIONS'))
        self.stdout.write('=' * 80)
        
        if dry_run:
            self.stdout.write(self.style.NOTICE('DRY RUN MODE - No changes will be made\n'))
        else:
            self.stdout.write(self.style.ERROR('LIVE MODE - Duplicates will be deleted!\n'))
        
        # Find duplicate questions by text within the same folder
        duplicates = Question.objects.values('folder_id', 'question_text', 'subject_id').annotate(
            count=Count('id')
        ).filter(count__gt=1).order_by('-count')
        
        self.stdout.write(f"\nFound {duplicates.count()} groups of duplicate questions\n")
        
        if duplicates.count() == 0:
            self.stdout.write(self.style.SUCCESS("No duplicate questions found! Database is clean."))
            return
        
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
            
            self.stdout.write(f"\n{idx}. {self.style.HTTP_INFO(subject_code)} | {folder_name}")
            self.stdout.write(f"   Question: {question_text[:80]}...")
            self.stdout.write(f"   Found {self.style.WARNING(str(count))} copies")
            
            # Get all questions with this exact match, ordered by creation date (oldest first)
            duplicate_questions = Question.objects.filter(
                folder_id=folder_id,
                question_text=question_text,
                subject_id=subject_id
            ).order_by('created_at', 'id')
            
            # Keep the first (oldest) question, delete the rest
            questions_to_delete = list(duplicate_questions[1:])  # Skip the first one
            
            if questions_to_delete:
                keeper = duplicate_questions[0]
                self.stdout.write(f"   {self.style.SUCCESS('Keeping:')} Question ID {keeper.id} (created {keeper.created_at})")
                if keeper.image:
                    self.stdout.write(f"            Image: {keeper.image.name}")
                
                self.stdout.write(f"   {self.style.ERROR('Deleting')} {len(questions_to_delete)} duplicate(s):")
                
                for q in questions_to_delete:
                    total_deleted += 1
                    output = f"     - ID {q.id} (created {q.created_at})"
                    if q.image:
                        output += f" | Image: {q.image.name}"
                    self.stdout.write(output)
                    
                    if not dry_run:
                        # Delete associated image file if it exists
                        if q.image:
                            try:
                                if hasattr(q.image, 'path') and os.path.exists(q.image.path):
                                    os.remove(q.image.path)
                                    self.stdout.write(f"       ✓ Deleted image file")
                            except Exception as e:
                                self.stdout.write(self.style.ERROR(f"       ✗ Error deleting image: {e}"))
                        
                        # Delete the duplicate question
                        q.delete()
                        self.stdout.write(self.style.SUCCESS(f"       ✓ Deleted question ID {q.id}"))
        
        self.stdout.write('\n' + '=' * 80)
        self.stdout.write(self.style.WARNING('SUMMARY'))
        self.stdout.write('=' * 80)
        self.stdout.write(f"Groups of duplicates found: {total_groups}")
        self.stdout.write(f"Total questions to delete: {total_deleted}")
        
        if dry_run:
            self.stdout.write(self.style.NOTICE('\n⚠️  This was a DRY RUN - no changes were made!'))
            self.stdout.write(self.style.NOTICE('Run without --dry-run flag to actually delete duplicates.'))
        else:
            self.stdout.write(self.style.SUCCESS('\n✓ Duplicate questions have been removed!'))
            self.stdout.write(self.style.SUCCESS('✓ Database cleaned successfully!'))
