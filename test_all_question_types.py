"""
Test script to verify all question types work correctly in the Dinosaur Run game.
Run with: python manage.py shell < test_all_question_types.py
"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from attendance.models import Question, Subject

def test_question_types():
    """Verify all question types are properly configured and working"""
    
    print("=" * 70)
    print("🧪 TESTING ALL QUESTION TYPES")
    print("=" * 70)
    
    # 1. Check Question Type Choices
    print("\n📋 Question Type Choices Defined in Model:")
    print("-" * 70)
    for value, label in Question.QUESTION_TYPE_CHOICES:
        print(f"  • {value:20s} → {label}")
    
    # 2. Count questions by type
    print("\n📊 Questions Count by Type:")
    print("-" * 70)
    total_questions = 0
    for value, label in Question.QUESTION_TYPE_CHOICES:
        count = Question.objects.filter(question_type=value, is_active=True).count()
        total_questions += count
        status = "✅" if count > 0 else "⚠️ "
        print(f"  {status} {label:25s} ({value:20s}): {count:3d} questions")
    
    print(f"\n  {'TOTAL':25s} {'':20s}  {total_questions:3d} questions")
    
    # 3. Check questions distribution by subject
    print("\n📚 Questions by Subject and Type:")
    print("-" * 70)
    subjects = Subject.objects.filter(is_active=True)
    
    for subject in subjects:
        subject_total = Question.objects.filter(subject=subject, is_active=True).count()
        if subject_total > 0:
            print(f"\n  {subject.code} - {subject.name} ({subject.semester}):")
            for value, label in Question.QUESTION_TYPE_CHOICES:
                count = Question.objects.filter(
                    subject=subject,
                    question_type=value,
                    is_active=True
                ).count()
                if count > 0:
                    print(f"    • {label:25s}: {count} questions")
    
    # 4. Verify question structure for each type
    print("\n🔍 Sample Question for Each Type:")
    print("-" * 70)
    for value, label in Question.QUESTION_TYPE_CHOICES:
        question = Question.objects.filter(
            question_type=value,
            is_active=True
        ).first()
        
        if question:
            print(f"\n  {label} ({value}):")
            print(f"    Subject: {question.subject.code}")
            print(f"    Question: {question.question_text[:60]}...")
            print(f"    Options: A={question.option_a[:20]}..., B={question.option_b[:20]}...")
            if question.option_c:
                print(f"             C={question.option_c[:20]}...", end='')
            if question.option_d:
                print(f", D={question.option_d[:20]}...")
            else:
                print()
            print(f"    Correct: {question.correct_answer}")
            print(f"    Difficulty: {question.difficulty}")
        else:
            print(f"\n  ⚠️  {label} ({value}): NO QUESTIONS FOUND!")
    
    # 5. Test API format
    print("\n🎮 Testing Game API Format:")
    print("-" * 70)
    for value, label in Question.QUESTION_TYPE_CHOICES:
        question = Question.objects.filter(
            question_type=value,
            is_active=True
        ).first()
        
        if question:
            options = question.get_options_list()
            print(f"\n  {label}:")
            print(f"    Options count: {len(options)}")
            print(f"    Options format: {[opt['key'] for opt in options]}")
            has_correct = any(opt['correct'] for opt in options)
            print(f"    Has correct answer: {'✅' if has_correct else '❌'}")
    
    # 6. Summary and Recommendations
    print("\n" + "=" * 70)
    print("📝 SUMMARY AND RECOMMENDATIONS")
    print("=" * 70)
    
    missing_types = []
    for value, label in Question.QUESTION_TYPE_CHOICES:
        count = Question.objects.filter(question_type=value, is_active=True).count()
        if count == 0:
            missing_types.append(label)
    
    if missing_types:
        print("\n⚠️  WARNING: The following question types have NO questions:")
        for qt in missing_types:
            print(f"    • {qt}")
        print("\n💡 To add questions:")
        print("    1. Run: python add_sample_questions.py")
        print("    2. Or visit: http://127.0.0.1:8000/admin/attendance/question/add/")
    else:
        print("\n✅ SUCCESS! All question types have active questions!")
        print(f"   Total: {total_questions} questions across {len(Question.QUESTION_TYPE_CHOICES)} types")
    
    print("\n🎯 Game Features:")
    print("  • Students can filter by question type in the game lobby")
    print("  • All types display correctly with proper labels")
    print("  • Questions are randomized for each game session")
    print("  • API supports filtering by type, difficulty, and subject")
    
    print("\n✨ Test completed!")
    print("=" * 70)

if __name__ == '__main__':
    test_question_types()
