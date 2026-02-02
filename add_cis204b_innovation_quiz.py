"""
Script to add Information System Innovation questions to CIS204B subject.
Mini Quiz - 10 Multiple Choice Questions

Run this with: python add_cis204b_innovation_quiz.py
"""

import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from attendance.models import Question, Subject

def add_cis204b_innovation_questions():
    """Add 10 Information System Innovation questions to CIS204B"""
    
    # Try to get CIS204B subject
    try:
        subject = Subject.objects.get(code='CIS204B', is_active=True)
        print(f"✅ Found subject: {subject.code} - {subject.name}")
    except Subject.DoesNotExist:
        print("❌ CIS204B subject not found or not active.")
        print("💡 Creating CIS204B subject...")
        subject = Subject.objects.create(
            code='CIS204B',
            name='Information System Innovation',
            is_active=True
        )
        print(f"✅ Created subject: {subject.code} - {subject.name}")
    
    # Check existing questions
    existing_count = Question.objects.filter(subject=subject).count()
    print(f"📊 Current questions in {subject.code}: {existing_count}")
    
    # Information System Innovation Questions
    innovation_questions = [
        {
            'question_type': 'multiple_choice',
            'difficulty': 'easy',
            'question_text': 'What is the main goal of information system innovation?',
            'option_a': 'To replace people completely',
            'option_b': 'To improve efficiency and decision-making',
            'option_c': 'To increase paper records',
            'option_d': 'To make systems more complex',
            'correct_answer': 'B',
            'explanation': 'The main goal of information system innovation is to improve efficiency and decision-making within organizations.'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'easy',
            'question_text': 'Which of the following best describes innovation?',
            'option_a': 'Copying old technology',
            'option_b': 'Creating or improving technology to add value',
            'option_c': 'Removing technology from organizations',
            'option_d': 'Using technology only for entertainment',
            'correct_answer': 'B',
            'explanation': 'Innovation involves creating or improving technology to add value to products, services, or processes.'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'easy',
            'question_text': 'Which technology allows devices to connect and share data over the internet?',
            'option_a': 'Robotics',
            'option_b': 'Automation',
            'option_c': 'Internet of Things (IoT)',
            'option_d': 'Virtual Reality',
            'correct_answer': 'C',
            'explanation': 'Internet of Things (IoT) enables devices to connect and share data over the internet.'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'easy',
            'question_text': 'What is an example of automation?',
            'option_a': 'A robot performing surgery',
            'option_b': 'A computer system automatically generating payroll',
            'option_c': 'A human controlling a drone manually',
            'option_d': 'Playing a video game',
            'correct_answer': 'B',
            'explanation': 'Automation involves systems performing tasks automatically, such as a computer system generating payroll without manual intervention.'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'easy',
            'question_text': 'Which technology is mainly focused on machines performing physical tasks?',
            'option_a': 'Cloud Computing',
            'option_b': 'Robotics',
            'option_c': 'Data Analytics',
            'option_d': 'E-commerce',
            'correct_answer': 'B',
            'explanation': 'Robotics focuses on machines that can perform physical tasks, often with some level of autonomy.'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'medium',
            'question_text': 'What is the role of cloud computing in innovation?',
            'option_a': 'Stores data only on USB drives',
            'option_b': 'Provides online storage and services',
            'option_c': 'Removes the need for the internet',
            'option_d': 'Slows down system access',
            'correct_answer': 'B',
            'explanation': 'Cloud computing provides online storage and services, enabling flexible and scalable access to computing resources.'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'medium',
            'question_text': 'Which of the following is an example of digital transformation?',
            'option_a': 'Writing records on paper',
            'option_b': 'Using typewriters',
            'option_c': 'Using online forms instead of manual forms',
            'option_d': 'Closing computer systems',
            'correct_answer': 'C',
            'explanation': 'Digital transformation involves moving from traditional methods to digital solutions, such as using online forms instead of manual paper forms.'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'medium',
            'question_text': 'What is a benefit of using innovative information systems?',
            'option_a': 'More errors',
            'option_b': 'Slower processing',
            'option_c': 'Better accuracy and speed',
            'option_d': 'Higher paper usage',
            'correct_answer': 'C',
            'explanation': 'Innovative information systems provide better accuracy and speed in processing information and completing tasks.'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'medium',
            'question_text': 'Which technology helps analyze large amounts of data for better decisions?',
            'option_a': 'Data Analytics',
            'option_b': 'Robotics',
            'option_c': 'Automation',
            'option_d': 'Virtual Reality',
            'correct_answer': 'A',
            'explanation': 'Data Analytics involves examining large datasets to uncover patterns and insights for better decision-making.'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'medium',
            'question_text': 'Why are innovations important to organizations?',
            'option_a': 'They make work harder',
            'option_b': 'They reduce competitiveness',
            'option_c': 'They help organizations adapt and grow',
            'option_d': 'They eliminate technology',
            'correct_answer': 'C',
            'explanation': 'Innovations are crucial because they help organizations adapt to changing environments, improve processes, and grow competitively.'
        }
    ]
    
    questions_added = 0
    questions_skipped = 0
    
    for q_data in innovation_questions:
        # Check if similar question already exists
        existing = Question.objects.filter(
            subject=subject,
            question_text=q_data['question_text']
        ).exists()
        
        if existing:
            print(f"⏭️  Skipped (already exists): {q_data['question_text'][:50]}...")
            questions_skipped += 1
            continue
        
        # Create the question
        question = Question.objects.create(
            subject=subject,
            question_type=q_data['question_type'],
            difficulty=q_data['difficulty'],
            question_text=q_data['question_text'],
            option_a=q_data['option_a'],
            option_b=q_data['option_b'],
            option_c=q_data['option_c'],
            option_d=q_data['option_d'],
            correct_answer=q_data['correct_answer'],
            explanation=q_data['explanation']
        )
        
        print(f"✅ Added: {question.question_text[:60]}...")
        questions_added += 1
    
    print(f"\n" + "="*70)
    print(f"📊 SUMMARY")
    print(f"="*70)
    print(f"✅ Questions added: {questions_added}")
    print(f"⏭️  Questions skipped: {questions_skipped}")
    print(f"📚 Total questions in {subject.code}: {Question.objects.filter(subject=subject).count()}")
    print(f"="*70)
    print(f"\n💡 Mini Quiz for {subject.code} - Information System Innovation is ready!")
    print(f"🎯 Total: 10 questions")
    
if __name__ == '__main__':
    add_cis204b_innovation_questions()
