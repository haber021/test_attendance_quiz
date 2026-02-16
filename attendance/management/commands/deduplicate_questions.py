from django.core.management.base import BaseCommand
from attendance.models import Question, QuestionFolder
from django.db.models import Count
from django.db import transaction


class Command(BaseCommand):
    help = 'Find and merge similar questions, keeping only unique questions with their images'

    def add_arguments(self, parser):
        parser.add_argument(
            '--execute',
            action='store_true',
            help='Actually perform the merge (default is dry-run)',
        )

    def handle(self, *args, **options):
        execute = options['execute']
        
        self.stdout.write('=' * 80)
        self.stdout.write(self.style.WARNING('QUESTION DEDUPLICATION UTILITY'))
        self.stdout.write('=' * 80)
        
        if not execute:
            self.stdout.write(self.style.NOTICE('\nDRY RUN MODE - No changes will be made'))
            self.stdout.write(self.style.NOTICE('Use --execute flag to actually perform the deduplication\n'))
        
        # Find all folders
        folders = QuestionFolder.objects.all().select_related('subject')
        
        total_removed = 0
        total_folders = 0
        
        for folder in folders:
            folder_info = f"{folder.subject.code} - {folder.name}"
            
            # Find duplicates in this folder
            duplicates = Question.objects.filter(folder=folder).values('question_text').annotate(
                count=Count('id')
            ).filter(count__gt=1)
            
            if duplicates.count() > 0:
                total_folders += 1
                self.stdout.write(f"\n{self.style.HTTP_INFO(folder_info)}")
                self.stdout.write(f"  Found {duplicates.count()} groups of duplicates")
                
                for dup in duplicates:
                    question_text = dup['question_text']
                    questions = Question.objects.filter(
                        folder=folder,
                        question_text=question_text
                    ).order_by('created_at')
                    
                    # Keep the first one (oldest)
                    keeper = questions.first()
                    duplicates_to_remove = list(questions[1:])
                    
                    self.stdout.write(f"\n  Question: {question_text[:60]}...")
                    self.stdout.write(f"    Keeping: ID {keeper.id} (created {keeper.created_at})")
                    if keeper.image:
                        self.stdout.write(f"             Image: {keeper.image.name}")
                    
                    for q in duplicates_to_remove:
                        total_removed += 1
                        output = f"    Removing: ID {q.id}"
                        if q.image:
                            output += f" (Image: {q.image.name})"
                        self.stdout.write(output)
                        
                        if execute:
                            # Delete image file if exists
                            if q.image:
                                try:
                                    import os
                                    if os.path.exists(q.image.path):
                                        os.remove(q.image.path)
                                        self.stdout.write(f"      ✓ Deleted image file")
                                except Exception as e:
                                    self.stdout.write(self.style.ERROR(f"      ✗ Error deleting image: {e}"))
                            
                            q.delete()
                            self.stdout.write(self.style.SUCCESS(f"      ✓ Removed duplicate"))
        
        # Also check for questions without a folder
        no_folder_duplicates = Question.objects.filter(folder__isnull=True).values('question_text', 'subject_id').annotate(
            count=Count('id')
        ).filter(count__gt=1)
        
        if no_folder_duplicates.count() > 0:
            total_folders += 1
            self.stdout.write(f"\n{self.style.HTTP_INFO('Questions without folder')}")
            self.stdout.write(f"  Found {no_folder_duplicates.count()} groups of duplicates")
            
            for dup in no_folder_duplicates:
                question_text = dup['question_text']
                subject_id = dup['subject_id']
                questions = Question.objects.filter(
                    folder__isnull=True,
                    question_text=question_text,
                    subject_id=subject_id
                ).order_by('created_at')
                
                # Keep the first one
                keeper = questions.first()
                duplicates_to_remove = list(questions[1:])
                
                self.stdout.write(f"\n  Question: {question_text[:60]}...")
                self.stdout.write(f"    Keeping: ID {keeper.id}")
                
                for q in duplicates_to_remove:
                    total_removed += 1
                    self.stdout.write(f"    Removing: ID {q.id}")
                    
                    if execute:
                        if q.image:
                            try:
                                import os
                                if os.path.exists(q.image.path):
                                    os.remove(q.image.path)
                            except:
                                pass
                        q.delete()
                        self.stdout.write(self.style.SUCCESS(f"      ✓ Removed duplicate"))
        
        # Summary
        self.stdout.write('\n' + '=' * 80)
        self.stdout.write(self.style.WARNING('SUMMARY'))
        self.stdout.write('=' * 80)
        self.stdout.write(f"Folders with duplicates: {total_folders}")
        self.stdout.write(f"Total duplicate questions found: {total_removed}")
        
        if execute:
            self.stdout.write(self.style.SUCCESS('\n✓ Deduplication complete!'))
        else:
            self.stdout.write(self.style.NOTICE('\n⚠️  DRY RUN - No changes were made'))
            self.stdout.write(self.style.NOTICE('Use --execute flag to perform the deduplication'))
