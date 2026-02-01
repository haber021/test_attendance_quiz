"""
Script to add sample questions to the database for the Dinosaur Run game.
Run this with: python manage.py shell < add_sample_questions.py
"""

import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from attendance.models import Question, Subject

def add_sample_questions():
    """Add sample questions for all active subjects"""
    
    # Get all active subjects
    subjects = Subject.objects.filter(is_active=True)
    
    if not subjects.exists():
        print("❌ No active subjects found. Please create subjects first in the admin panel.")
        return
    
    print(f"📚 Found {subjects.count()} active subjects")
    
    questions_added = 0
    
    for subject in subjects:
        # Check if questions already exist for this subject
        existing_count = Question.objects.filter(subject=subject).count()
        print(f"\n📖 {subject.name} ({subject.code}) - {existing_count} existing questions")
        
        # Sample questions for each subject - covering ALL 5 question types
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
                'option_d': 'Relying on others\' notes',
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
                'question_type': 'calculation',
                'difficulty': 'medium',
                'question_text': f'If you study {subject.name} for 2 hours daily, how many hours will you study in a week?',
                'option_a': '10 hours',
                'option_b': '14 hours',
                'option_c': '12 hours',
                'option_d': '16 hours',
                'correct_answer': 'B',
                'explanation': '2 hours × 7 days = 14 hours per week of study time.'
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
                print(f"  ✅ Added: {q_data['question_text'][:60]}...")
            else:
                print(f"  ⏭️  Skipped (exists): {q_data['question_text'][:60]}...")
    
    print(f"\n✨ Successfully added {questions_added} new questions!")
    print(f"🎮 You can now play the Dinosaur Run game with ALL question types!")
    print(f"\n📊 Question Types Available:")
    print(f"   • Multiple Choice - General knowledge questions")
    print(f"   • True/False - Quick yes/no questions")
    print(f"   • Calculation - Math and problem-solving questions")
    print(f"   • Concept Understanding - Testing core concepts")
    print(f"   • Application - Real-world scenario questions")
    print(f"\n💡 To add more specific questions for your subjects:")
    print(f"   Visit: http://127.0.0.1:8000/admin/attendance/question/add/")
    print(f"\n🧪 To test all question types:")
    print(f"   Run: python test_all_question_types.py")

if __name__ == '__main__':
    add_sample_questions()
