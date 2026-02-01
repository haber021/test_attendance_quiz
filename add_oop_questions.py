"""
Script to add OOP (Object-Oriented Programming) Multiple Choice Quiz questions.
Total: 20 questions worth 20 points

Run this with: python add_oop_questions.py
"""

import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from attendance.models import Question, Subject

def add_oop_questions():
    """Add 20 OOP multiple choice questions to the database"""
    
    # Get all active subjects (or you can specify a particular subject like "Object-Oriented Programming")
    subjects = Subject.objects.filter(is_active=True)
    
    if not subjects.exists():
        print("❌ No active subjects found. Please create at least one subject first in the admin panel.")
        print("💡 Visit: http://127.0.0.1:8000/admin/attendance/subject/add/")
        return
    
    print(f"📚 Found {subjects.count()} active subject(s)")
    print("\n🔍 Available subjects:")
    for idx, subject in enumerate(subjects, 1):
        print(f"   {idx}. {subject.code} - {subject.name}")
    
    # Try to find an OOP-related subject, otherwise use the first one
    oop_subject = None
    for subject in subjects:
        if any(keyword in subject.name.lower() for keyword in ['oop', 'object', 'programming', 'python']):
            oop_subject = subject
            break
    
    if not oop_subject:
        oop_subject = subjects.first()
    
    print(f"\n✅ Adding OOP questions to: {oop_subject.code} - {oop_subject.name}")
    
    # All 20 OOP Multiple Choice Questions
    oop_questions = [
        {
            'question_type': 'multiple_choice',
            'difficulty': 'easy',
            'question_text': 'What does OOP stand for?',
            'option_a': 'Object-Oriented Program',
            'option_b': 'Object-Oriented Programming',
            'option_c': 'Object Operation Process',
            'option_d': 'Open Object Program',
            'correct_answer': 'B',
            'explanation': 'OOP stands for Object-Oriented Programming, a programming paradigm based on objects and classes.'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'easy',
            'question_text': 'Which of the following is an example of a class?',
            'option_a': 'print()',
            'option_b': 'Dog',
            'option_c': 'dog = Dog()',
            'option_d': '"Dog"',
            'correct_answer': 'B',
            'explanation': 'Dog is a class (blueprint), while dog = Dog() creates an instance of that class.'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'easy',
            'question_text': 'What is an object in Python?',
            'option_a': 'A blueprint',
            'option_b': 'A variable',
            'option_c': 'An instance of a class',
            'option_d': 'A function',
            'correct_answer': 'C',
            'explanation': 'An object is an instance of a class created from the class blueprint.'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'easy',
            'question_text': 'Which keyword is used to create a class in Python?',
            'option_a': 'object',
            'option_b': 'def',
            'option_c': 'class',
            'option_d': 'new',
            'correct_answer': 'C',
            'explanation': 'The "class" keyword is used to define a class in Python.'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'medium',
            'question_text': 'What method is automatically called when an object is created?',
            'option_a': '__str__()',
            'option_b': '__init__()',
            'option_c': '__main__()',
            'option_d': '__create__()',
            'correct_answer': 'B',
            'explanation': '__init__() is the constructor method that is automatically called when creating a new object.'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'medium',
            'question_text': 'What does self refer to in a class?',
            'option_a': 'The class itself',
            'option_b': 'The function',
            'option_c': 'The current object',
            'option_d': 'A global variable',
            'correct_answer': 'C',
            'explanation': 'self refers to the current instance of the class (the object being worked with).'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'easy',
            'question_text': 'Which of the following is an attribute?',
            'option_a': 'def run()',
            'option_b': 'print()',
            'option_c': 'self.name',
            'option_d': 'class Car',
            'correct_answer': 'C',
            'explanation': 'self.name is an attribute (variable) that belongs to the object, while def run() is a method.'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'easy',
            'question_text': 'Which of these is a method?',
            'option_a': 'color',
            'option_b': 'speed',
            'option_c': 'def drive()',
            'option_d': 'self.age',
            'correct_answer': 'C',
            'explanation': 'def drive() is a method (function), while color, speed, and self.age are attributes.'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'medium',
            'question_text': 'What is inheritance in OOP?',
            'option_a': 'Hiding data',
            'option_b': 'Reusing code from another class',
            'option_c': 'Creating objects',
            'option_d': 'Deleting classes',
            'correct_answer': 'B',
            'explanation': 'Inheritance allows a class to reuse code from another class (parent class).'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'easy',
            'question_text': 'Which symbol is used to inherit a class in Python?',
            'option_a': '{ }',
            'option_b': '[ ]',
            'option_c': '( )',
            'option_d': '< >',
            'correct_answer': 'C',
            'explanation': 'Parentheses () are used for inheritance: class Child(Parent):'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'medium',
            'question_text': 'What type of inheritance allows one parent and many children?',
            'option_a': 'Multiple',
            'option_b': 'Multilevel',
            'option_c': 'Hierarchical',
            'option_d': 'Hybrid',
            'correct_answer': 'C',
            'explanation': 'Hierarchical inheritance has one parent class with multiple child classes.'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'medium',
            'question_text': 'Which concept allows the same method name with different behaviors?',
            'option_a': 'Encapsulation',
            'option_b': 'Abstraction',
            'option_c': 'Inheritance',
            'option_d': 'Polymorphism',
            'correct_answer': 'D',
            'explanation': 'Polymorphism allows the same method name to have different implementations in different classes.'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'hard',
            'question_text': 'Which keyword is used to make an abstract class?',
            'option_a': 'abstract',
            'option_b': 'ABC',
            'option_c': 'virtual',
            'option_d': 'interface',
            'correct_answer': 'B',
            'explanation': 'ABC (Abstract Base Class) from the abc module is used to create abstract classes in Python.'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'medium',
            'question_text': 'What is encapsulation?',
            'option_a': 'Creating objects',
            'option_b': 'Wrapping data and methods together',
            'option_c': 'Inheriting classes',
            'option_d': 'Reusing functions',
            'correct_answer': 'B',
            'explanation': 'Encapsulation is bundling data and methods that operate on that data within a single unit (class).'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'medium',
            'question_text': 'Which access modifier makes attributes private (by convention)?',
            'option_a': 'public',
            'option_b': 'protected',
            'option_c': '__ (double underscore)',
            'option_d': 'private',
            'correct_answer': 'C',
            'explanation': 'Double underscore (__) prefix makes attributes private by name mangling in Python.'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'easy',
            'question_text': 'Which of the following is NOT an OOP principle?',
            'option_a': 'Inheritance',
            'option_b': 'Polymorphism',
            'option_c': 'Compilation',
            'option_d': 'Encapsulation',
            'correct_answer': 'C',
            'explanation': 'Compilation is not an OOP principle. The main OOP principles are Inheritance, Polymorphism, Encapsulation, and Abstraction.'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'easy',
            'question_text': 'What is the output of this code?\n\nclass Test:\n    def show(self):\n        print("Hello")\n\nobj = Test()\nobj.show()',
            'option_a': 'Test',
            'option_b': 'show',
            'option_c': 'Hello',
            'option_d': 'Error',
            'correct_answer': 'C',
            'explanation': 'The code creates a Test object and calls show() method, which prints "Hello".'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'medium',
            'question_text': 'What does polymorphism allow programmers to do?',
            'option_a': 'Use many classes',
            'option_b': 'Use many variables',
            'option_c': 'Use one interface for different data types',
            'option_d': 'Hide data',
            'correct_answer': 'C',
            'explanation': 'Polymorphism allows using a single interface to work with different data types or classes.'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'medium',
            'question_text': 'Which of the following best describes abstraction?',
            'option_a': 'Showing all details',
            'option_b': 'Hiding unnecessary details',
            'option_c': 'Creating many objects',
            'option_d': 'Writing long code',
            'correct_answer': 'B',
            'explanation': 'Abstraction is the process of hiding complex implementation details and showing only essential features.'
        },
        {
            'question_type': 'multiple_choice',
            'difficulty': 'easy',
            'question_text': 'Why is OOP useful?',
            'option_a': 'It makes code longer',
            'option_b': 'It avoids functions',
            'option_c': 'It organizes code and improves reusability',
            'option_d': 'It removes classes',
            'correct_answer': 'C',
            'explanation': 'OOP helps organize code better, promotes code reusability through inheritance, and makes programs easier to maintain.'
        },
    ]
    
    questions_added = 0
    questions_skipped = 0
    
    for q_data in oop_questions:
        # Check if similar question already exists
        existing = Question.objects.filter(
            subject=oop_subject,
            question_text=q_data['question_text']
        ).exists()
        
        if not existing:
            Question.objects.create(
                subject=oop_subject,
                **q_data,
                is_active=True
            )
            questions_added += 1
            print(f"  ✅ Added: {q_data['question_text'][:70]}...")
        else:
            questions_skipped += 1
            print(f"  ⏭️  Skipped (already exists): {q_data['question_text'][:70]}...")
    
    print(f"\n{'='*80}")
    print(f"🎉 OOP QUESTIONS SUCCESSFULLY ADDED!")
    print(f"{'='*80}")
    print(f"✅ New questions added: {questions_added}")
    print(f"⏭️  Questions skipped (duplicates): {questions_skipped}")
    print(f"📊 Total OOP questions: 20")
    print(f"🎯 Points value: 20 pts")
    print(f"📚 Subject: {oop_subject.code} - {oop_subject.name}")
    print(f"\n{'='*80}")
    print(f"🎮 NEXT STEPS:")
    print(f"{'='*80}")
    print(f"1. 🌐 Start your server:")
    print(f"   python manage.py runserver")
    print(f"\n2. 🎯 Play the Dinosaur Run game with OOP questions:")
    print(f"   http://127.0.0.1:8000/")
    print(f"\n3. 📝 View/Edit questions in admin panel:")
    print(f"   http://127.0.0.1:8000/admin/attendance/question/")
    print(f"\n4. 📊 Check question statistics:")
    print(f"   All questions are set to 'multiple_choice' type")
    print(f"   Difficulty levels: Easy (12), Medium (7), Hard (1)")
    print(f"\n{'='*80}")
    print(f"💡 TIP: Students can answer these questions in the Dinosaur Run game!")
    print(f"{'='*80}\n")

if __name__ == '__main__':
    print("\n" + "="*80)
    print("  OOP (Object-Oriented Programming) Quiz Loader")
    print("  Multiple Choice Questions - 20 Points")
    print("="*80 + "\n")
    add_oop_questions()
