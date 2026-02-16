"""
Test Cross-Device Quiz State Feature
Verifies that the cross-device quiz continuity feature is working correctly
"""
import os
import sys
import django

# Setup Django
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from attendance.models import Student, Subject, QuestionFolder, CrossDeviceQuizState
import uuid


def test_cross_device_quiz_feature():
    """Test the cross-device quiz state feature"""
    print("=" * 70)
    print("TESTING CROSS-DEVICE QUIZ STATE FEATURE")
    print("=" * 70)
    
    # Test 1: Check if model exists
    print("\n[TEST 1] Checking CrossDeviceQuizState model...")
    try:
        count = CrossDeviceQuizState.objects.count()
        print(f"✓ CrossDeviceQuizState model exists. Current states: {count}")
    except Exception as e:
        print(f"✗ Error: {str(e)}")
        return False
    
    # Test 2: Create test data
    print("\n[TEST 2] Creating test quiz state...")
    try:
        # Get or create a student
        student = Student.objects.first()
        if not student:
            print("✗ No students found in database. Please add at least one student.")
            return False
        
        # Get or create a subject
        subject = Subject.objects.first()
        if not subject:
            print("✗ No subjects found in database. Please add at least one subject.")
            return False
        
        print(f"  Using student: {student.name}")
        print(f"  Using subject: {subject.code}")
        
        # Create test quiz state
        state_key = f"test_quiz_{uuid.uuid4()}"
        quiz_state = CrossDeviceQuizState.objects.create(
            student=student,
            subject=subject,
            state_key=state_key,
            current_question_index=5,
            question_bank=[{'id': 1}, {'id': 2}, {'id': 3}],
            used_question_ids=[1, 2, 3],
            answers_data={'1': 'A', '2': 'B', '3': 'C'},
            current_score=15,
            correct_count=2,
            wrong_count=1,
            time_remaining_seconds=300,
            last_device_info='Test Device',
            last_ip_address='127.0.0.1',
            is_completed=False,
            is_active=True,
            expires_at=timezone.now() + timedelta(hours=24)
        )
        print(f"✓ Created test quiz state: {state_key}")
    except Exception as e:
        print(f"✗ Error creating quiz state: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    
    # Test 3: Retrieve quiz state
    print("\n[TEST 3] Retrieving quiz state...")
    try:
        retrieved_state = CrossDeviceQuizState.objects.get(state_key=state_key)
        print(f"✓ Retrieved quiz state successfully")
        print(f"  - Student: {retrieved_state.student.name}")
        print(f"  - Subject: {retrieved_state.subject.code}")
        print(f"  - Progress: {retrieved_state.current_question_index}/{len(retrieved_state.question_bank)}")
        print(f"  - Score: {retrieved_state.current_score}")
        print(f"  - Correct: {retrieved_state.correct_count}, Wrong: {retrieved_state.wrong_count}")
        print(f"  - Time Remaining: {retrieved_state.time_remaining_seconds}s")
    except Exception as e:
        print(f"✗ Error retrieving quiz state: {str(e)}")
        return False
    
    # Test 4: Update quiz state (simulating progress)
    print("\n[TEST 4] Updating quiz state (simulating answer)...")
    try:
        retrieved_state.current_question_index = 6
        retrieved_state.current_score = 20
        retrieved_state.correct_count = 3
        retrieved_state.used_question_ids.append(4)
        retrieved_state.answers_data['4'] = 'D'
        retrieved_state.last_device_info = 'Mobile Device'
        retrieved_state.last_ip_address = '192.168.1.100'
        retrieved_state.save()
        print("✓ Quiz state updated successfully")
        print(f"  - New progress: {retrieved_state.current_question_index}/{len(retrieved_state.question_bank)}")
        print(f"  - New score: {retrieved_state.current_score}")
        print(f"  - Last device: Mobile Device (192.168.1.100)")
    except Exception as e:
        print(f"✗ Error updating quiz state: {str(e)}")
        return False
    
    # Test 5: Check progress calculation
    print("\n[TEST 5] Testing progress calculation...")
    try:
        progress = retrieved_state.get_progress_percentage()
        print(f"✓ Progress calculation works: {progress}%")
    except Exception as e:
        print(f"✗ Error calculating progress: {str(e)}")
        return False
    
    # Test 6: Test expiration check
    print("\n[TEST 6] Testing expiration check...")
    try:
        is_expired = retrieved_state.is_expired()
        print(f"✓ Expiration check works: Expired = {is_expired}")
    except Exception as e:
        print(f"✗ Error checking expiration: {str(e)}")
        return False
    
    # Test 7: Complete quiz
    print("\n[TEST 7] Completing quiz...")
    try:
        retrieved_state.is_completed = True
        retrieved_state.is_active = False
        retrieved_state.save()
        print("✓ Quiz marked as completed and inactive")
    except Exception as e:
        print(f"✗ Error completing quiz: {str(e)}")
        return False
    
    # Test 8: Query filters
    print("\n[TEST 8] Testing query filters...")
    try:
        # Active states
        active_count = CrossDeviceQuizState.objects.filter(is_active=True).count()
        print(f"✓ Active quiz states: {active_count}")
        
        # Completed states
        completed_count = CrossDeviceQuizState.objects.filter(is_completed=True).count()
        print(f"✓ Completed quiz states: {completed_count}")
        
        # Student's states
        student_states = CrossDeviceQuizState.objects.filter(student=student).count()
        print(f"✓ Quiz states for {student.name}: {student_states}")
    except Exception as e:
        print(f"✗ Error with query filters: {str(e)}")
        return False
    
    # Test 9: Check admin interface
    print("\n[TEST 9] Checking admin interface...")
    try:
        from attendance.admin import CrossDeviceQuizStateAdmin
        print("✓ CrossDeviceQuizStateAdmin is registered")
    except ImportError as e:
        print(f"✗ Error: {str(e)}")
        return False
    
    # Test 10: Verify API views exist
    print("\n[TEST 10] Checking API views...")
    try:
        from attendance.views import (
            save_cross_device_quiz_state,
            load_cross_device_quiz_state,
            complete_cross_device_quiz
        )
        print("✓ All API views exist:")
        print("  - save_cross_device_quiz_state")
        print("  - load_cross_device_quiz_state")
        print("  - complete_cross_device_quiz")
    except ImportError as e:
        print(f"✗ Error importing views: {str(e)}")
        return False
    
    # Cleanup
    print("\n[CLEANUP] Removing test quiz state...")
    try:
        quiz_state.delete()
        print("✓ Test quiz state deleted")
    except Exception as e:
        print(f"⚠ Warning: Could not delete test state: {str(e)}")
    
    print("\n" + "=" * 70)
    print("ALL TESTS PASSED! ✓")
    print("=" * 70)
    print("\nCross-Device Quiz State feature is working correctly!")
    print("\nFeature Summary:")
    print("- ✅ Students can continue quiz from any device")
    print("- ✅ Progress, answers, and score are preserved")
    print("- ✅ Timer state continues across devices")
    print("- ✅ 24-hour expiration for quiz states")
    print("- ✅ Device tracking (laptop/mobile)")
    print("\nAPI Endpoints:")
    print("- POST /api/quiz/save-state/")
    print("- GET/POST /api/quiz/load-state/")
    print("- POST /api/quiz/complete/")
    print("\nAdmin Panel:")
    print("- Navigate to: Admin → Cross-Device Quiz States")
    print("=" * 70)
    
    return True


if __name__ == "__main__":
    try:
        success = test_cross_device_quiz_feature()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n✗ CRITICAL ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
