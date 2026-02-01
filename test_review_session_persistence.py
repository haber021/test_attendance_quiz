"""
Test script for Quiz Review Session Persistence

This script verifies that the review session persistence system works correctly.
"""

import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from attendance.models import Student, Subject, QuizReviewSession
from django.utils import timezone
import json

def test_review_session_persistence():
    print("=" * 60)
    print("Testing Quiz Review Session Persistence")
    print("=" * 60)
    
    # Test 1: Check if model exists
    print("\n[TEST 1] Checking if QuizReviewSession model exists...")
    try:
        QuizReviewSession.objects.all()
        print("✅ QuizReviewSession model exists")
    except Exception as e:
        print(f"❌ QuizReviewSession model error: {e}")
        return
    
    # Test 2: Create a test review session
    print("\n[TEST 2] Creating test review session...")
    try:
        student = Student.objects.first()
        if not student:
            print("❌ No students found in database")
            return
        
        subject = Subject.objects.first()
        if not subject:
            print("❌ No subjects found in database")
            return
        
        test_answers = [
            {
                "question": {
                    "id": 1,
                    "question": "Test question 1",
                    "options": [
                        {"key": "A", "text": "Option A", "correct": True},
                        {"key": "B", "text": "Option B", "correct": False}
                    ]
                },
                "selectedOption": {"key": "A", "text": "Option A", "correct": True},
                "isCorrect": True,
                "timeTaken": 5
            }
        ]
        
        test_player_state = {
            "score": 100,
            "correct": 1,
            "totalQuestions": 1,
            "questionIndex": 1
        }
        
        test_timer_data = {
            "timeElapsed": "00:05",
            "timerEnabled": False,
            "showAnswerFeedback": False
        }
        
        session = QuizReviewSession.objects.create(
            student=student,
            subject=subject,
            session_key=f"test_session_{timezone.now().timestamp()}",
            answers_data=test_answers,
            player_state=test_player_state,
            timer_data=test_timer_data,
            expires_at=timezone.now() + timezone.timedelta(hours=24)
        )
        
        print(f"✅ Created test review session: {session.session_key}")
        print(f"   Student: {student.name}")
        print(f"   Subject: {subject.name}")
        print(f"   Answers: {len(session.answers_data)} questions")
        
    except Exception as e:
        print(f"❌ Error creating test session: {e}")
        return
    
    # Test 3: Retrieve the session
    print("\n[TEST 3] Retrieving saved review session...")
    try:
        retrieved_session = QuizReviewSession.objects.get(session_key=session.session_key)
        print("✅ Successfully retrieved session")
        print(f"   Score: {retrieved_session.player_state['score']}")
        print(f"   Correct: {retrieved_session.player_state['correct']}")
        print(f"   Time Elapsed: {retrieved_session.timer_data['timeElapsed']}")
        
    except Exception as e:
        print(f"❌ Error retrieving session: {e}")
        return
    
    # Test 4: Check expiration
    print("\n[TEST 4] Checking session expiration...")
    try:
        is_expired = retrieved_session.is_expired()
        print(f"✅ Session expiration check works")
        print(f"   Is Expired: {is_expired}")
        print(f"   Expires At: {retrieved_session.expires_at}")
        
    except Exception as e:
        print(f"❌ Error checking expiration: {e}")
    
    # Test 5: Update session
    print("\n[TEST 5] Updating review session...")
    try:
        retrieved_session.player_state['score'] = 200
        retrieved_session.save()
        
        updated_session = QuizReviewSession.objects.get(session_key=session.session_key)
        assert updated_session.player_state['score'] == 200
        print("✅ Successfully updated session")
        print(f"   New Score: {updated_session.player_state['score']}")
        
    except Exception as e:
        print(f"❌ Error updating session: {e}")
    
    # Test 6: Delete session
    print("\n[TEST 6] Deleting review session...")
    try:
        session_key = session.session_key
        session.delete()
        
        # Verify deletion
        exists = QuizReviewSession.objects.filter(session_key=session_key).exists()
        if not exists:
            print("✅ Successfully deleted session")
        else:
            print("❌ Session still exists after deletion")
        
    except Exception as e:
        print(f"❌ Error deleting session: {e}")
    
    # Test 7: Check for existing sessions
    print("\n[TEST 7] Checking existing review sessions...")
    try:
        all_sessions = QuizReviewSession.objects.all()
        print(f"✅ Total review sessions in database: {all_sessions.count()}")
        
        if all_sessions.exists():
            print("\n   Recent Sessions:")
            for sess in all_sessions[:5]:
                print(f"   - {sess.student.name} | {sess.subject.code} | {sess.session_key[:30]}...")
        
    except Exception as e:
        print(f"❌ Error checking sessions: {e}")
    
    print("\n" + "=" * 60)
    print("Testing Complete!")
    print("=" * 60)

if __name__ == '__main__':
    test_review_session_persistence()
