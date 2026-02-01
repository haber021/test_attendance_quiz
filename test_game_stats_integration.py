"""
Test script to verify the game statistics integration is working
"""
import os
import sys
import django

# Setup Django
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from attendance.models import Student, Subject, Question, GameSession
from django.contrib.auth.models import User

def test_game_stats():
    print("=" * 60)
    print("TESTING GAME STATISTICS INTEGRATION")
    print("=" * 60)
    
    # Check if models are properly set up
    print("\n1. Checking GameSession model...")
    try:
        count = GameSession.objects.count()
        print(f"   ✓ GameSession model accessible. Current records: {count}")
    except Exception as e:
        print(f"   ✗ Error accessing GameSession: {e}")
        return False
    
    # Check if students exist
    print("\n2. Checking for students...")
    students = Student.objects.all()[:5]
    if students:
        print(f"   ✓ Found {students.count()} students")
        for s in students:
            print(f"     - {s.name} ({s.rfid_id})")
    else:
        print("   ! No students found in database")
    
    # Check if subjects exist
    print("\n3. Checking for subjects...")
    subjects = Subject.objects.filter(is_active=True)[:5]
    if subjects:
        print(f"   ✓ Found {subjects.count()} active subjects")
        for subj in subjects:
            print(f"     - {subj.code}: {subj.name}")
    else:
        print("   ! No active subjects found")
    
    # Check if questions exist
    print("\n4. Checking for questions...")
    questions = Question.objects.filter(is_active=True)[:5]
    if questions:
        print(f"   ✓ Found {questions.count()} active questions")
        for q in questions:
            print(f"     - {q.subject.code}: {q.question_text[:50]}...")
    else:
        print("   ! No active questions found")
    
    # Check game sessions
    print("\n5. Checking game sessions...")
    sessions = GameSession.objects.all().select_related('student', 'subject', 'question')[:10]
    if sessions:
        print(f"   ✓ Found {sessions.count()} game sessions")
        for session in sessions:
            status = "✓ Correct" if session.is_correct else "✗ Wrong"
            print(f"     - {session.student.name} | {session.subject.code} | {status} | Score: {session.game_score}")
    else:
        print("   ! No game sessions found yet. Play the game to generate statistics!")
    
    # Check if statistics would work
    print("\n6. Testing statistics calculation...")
    if students.exists():
        test_student = students.first()
        student_sessions = GameSession.objects.filter(student=test_student)
        total = student_sessions.count()
        correct = student_sessions.filter(is_correct=True).count()
        rate = round((correct / total * 100) if total > 0 else 0, 2)
        print(f"   Student: {test_student.name}")
        print(f"   Total questions answered: {total}")
        print(f"   Correct answers: {correct}")
        print(f"   Success rate: {rate}%")
        
        if total > 0:
            print("   ✓ Statistics calculation working!")
        else:
            print("   ! No sessions for this student. Play the game first!")
    
    print("\n" + "=" * 60)
    print("TEST COMPLETE")
    print("=" * 60)
    print("\nNEXT STEPS:")
    print("1. Login as a student: http://127.0.0.1:8000/student/login/")
    print("2. Play the Dinosaur Game: http://127.0.0.1:8000/student/dino-game/")
    print("3. Answer some questions")
    print("4. View statistics: http://127.0.0.1:8000/student/answer-statistics/")
    print("=" * 60)
    
    return True

if __name__ == '__main__':
    test_game_stats()
