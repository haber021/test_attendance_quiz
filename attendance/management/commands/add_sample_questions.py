from django.core.management.base import BaseCommand
from attendance.models import Question, Subject


class Command(BaseCommand):
    help = 'Add sample questions to the database for the Dinosaur Run game'

    def handle(self, *args, **options):
        # Get all active subjects
        subjects = Subject.objects.filter(is_active=True)
        
        if not subjects.exists():
            self.stdout.write(self.style.ERROR('No active subjects found. Please create subjects first in the admin panel.'))
            return
        
        self.stdout.write(self.style.SUCCESS(f'Found {subjects.count()} active subjects'))
        
        questions_added = 0
        
        for subject in subjects:
            # Check if questions already exist for this subject
            existing_count = Question.objects.filter(subject=subject).count()
            self.stdout.write(f'\n{subject.name} ({subject.code}) - {existing_count} existing questions')
            
            # Sample questions for each subject
            sample_questions = [
                {
                    'question_type': 'multiple_choice',
                    'difficulty': 'easy',
                    'question_text': f'What is a fundamental concept in {subject.name}?',
                    'option_a': 'Understanding the basics',
                    'option_b': 'Ignoring the fundamentals',
                    'option_c': 'Skipping important topics',
                    'option_d': 'Not studying at all',
                    'correct_answer': 'A',
                    'explanation': 'Understanding the basics is fundamental in any subject.'
                },
                {
                    'question_type': 'multiple_choice',
                    'difficulty': 'medium',
                    'question_text': f'Which approach is best for mastering {subject.name}?',
                    'option_a': 'Cramming before exams',
                    'option_b': 'Regular practice and review',
                    'option_c': 'Only memorizing formulas',
                    'option_d': 'Relying on others notes',
                    'correct_answer': 'B',
                    'explanation': 'Regular practice and review lead to better understanding and retention.'
                },
                {
                    'question_type': 'true_false',
                    'difficulty': 'easy',
                    'question_text': f'{subject.name} requires consistent study and practice.',
                    'option_a': 'True',
                    'option_b': 'False',
                    'option_c': '',
                    'option_d': '',
                    'correct_answer': 'A',
                    'explanation': 'Consistent study and practice are essential for mastering any subject.'
                },
                {
                    'question_type': 'concept',
                    'difficulty': 'medium',
                    'question_text': f'What is the primary goal of studying {subject.name}?',
                    'option_a': 'Just passing the exam',
                    'option_b': 'Gaining practical knowledge and skills',
                    'option_c': 'Memorizing everything',
                    'option_d': 'Competing with classmates',
                    'correct_answer': 'B',
                    'explanation': 'The primary goal is to gain practical knowledge and skills for real-world application.'
                },
                {
                    'question_type': 'application',
                    'difficulty': 'hard',
                    'question_text': f'How would you apply concepts from {subject.name} in real-world scenarios?',
                    'option_a': 'By understanding underlying principles',
                    'option_b': 'By ignoring theory',
                    'option_c': 'By only following examples',
                    'option_d': 'By avoiding practical work',
                    'correct_answer': 'A',
                    'explanation': 'Understanding underlying principles allows for flexible application in various scenarios.'
                },
            ]
            
            for q_data in sample_questions:
                # Check if similar question exists
                existing = Question.objects.filter(
                    subject=subject,
                    question_text=q_data['question_text']
                ).exists()
                
                if not existing:
                    Question.objects.create(
                        subject=subject,
                        **q_data,
                        is_active=True
                    )
                    questions_added += 1
                    self.stdout.write(self.style.SUCCESS(f"  Added: {q_data['question_text'][:60]}..."))
                else:
                    self.stdout.write(f"  Skipped (exists): {q_data['question_text'][:60]}...")
        
        self.stdout.write(self.style.SUCCESS(f'\nSuccessfully added {questions_added} new questions!'))
        self.stdout.write(self.style.SUCCESS('You can now play the Dinosaur Run game!'))
        self.stdout.write(self.style.WARNING('\nTo add more specific questions for your subjects:'))
        self.stdout.write('   Visit: http://127.0.0.1:8000/admin/attendance/question/add/')
