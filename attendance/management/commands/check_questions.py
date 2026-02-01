from django.core.management.base import BaseCommand
from attendance.models import Question, Subject


class Command(BaseCommand):
    help = 'Check questions in the database'

    def handle(self, *args, **options):
        total = Question.objects.count()
        active = Question.objects.filter(is_active=True).count()
        
        self.stdout.write(self.style.SUCCESS(f'Total questions: {total}'))
        self.stdout.write(self.style.SUCCESS(f'Active questions: {active}'))
        self.stdout.write('\nQuestions by subject:')
        
        for subject in Subject.objects.filter(is_active=True):
            count = Question.objects.filter(subject=subject, is_active=True).count()
            self.stdout.write(f'  {subject.name} ({subject.code}): {count} questions')
            
            # Show a sample question
            sample = Question.objects.filter(subject=subject, is_active=True).first()
            if sample:
                self.stdout.write(f'    Sample: {sample.question_text[:80]}...')
