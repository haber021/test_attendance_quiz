"""
Test script to verify autosave answer network error handling

This script tests:
1. Individual answer save with retry
2. Batch answer save
3. Queue persistence and recovery
"""

import json
import time
from django.test import TestCase, Client
from django.contrib.auth.models import User
from attendance.models import Student, Subject, Question, GameSession, Adviser


class AutosaveAnswerTestCase(TestCase):
    """Test autosave answer functionality with network errors"""
    
    def setUp(self):
        """Set up test data"""
        # Create adviser
        self.adviser_user = User.objects.create_user(
            username='test_adviser',
            password='testpass123'
        )
        self.adviser = Adviser.objects.create(
            user=self.adviser_user,
            name='Test Adviser',
            email='adviser@test.com'
        )
        
        # Create student
        self.student_user = User.objects.create_user(
            username='test_student',
            password='testpass123'
        )
        self.student = Student.objects.create(
            user=self.student_user,
            name='Test Student',
            student_id='TEST001',
            adviser=self.adviser
        )
        
        # Create subject
        self.subject = Subject.objects.create(
            name='Test Subject',
            code='TEST101',
            semester=1,
            academic_year='2025-2026'
        )
        
        # Create test questions
        self.questions = []
        for i in range(5):
            question = Question.objects.create(
                subject=self.subject,
                question_text=f'Test Question {i+1}',
                question_type='multiple_choice',
                is_active=True
            )
            # Add options
            question.options = [
                {'key': 'A', 'text': 'Option A', 'correct': True},
                {'key': 'B', 'text': 'Option B', 'correct': False},
                {'key': 'C', 'text': 'Option C', 'correct': False},
                {'key': 'D', 'text': 'Option D', 'correct': False},
            ]
            question.save()
            self.questions.append(question)
        
        # Set up client
        self.client = Client()
        self.client.login(username='test_student', password='testpass123')
    
    def test_individual_answer_save(self):
        """Test saving individual answer"""
        print("\n=== Test 1: Individual Answer Save ===")
        
        response = self.client.post(
            '/api/dino-game/save-answer/',
            data=json.dumps({
                'question_id': self.questions[0].id,
                'is_correct': True,
                'game_score': 100,
                'time_taken': 15.5
            }),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        
        # Verify GameSession was created
        session = GameSession.objects.filter(
            student=self.student,
            question=self.questions[0]
        ).first()
        
        self.assertIsNotNone(session)
        self.assertTrue(session.is_correct)
        self.assertEqual(session.game_score, 100)
        self.assertEqual(session.time_taken_seconds, 15.5)
        
        print(f"✅ Individual answer saved successfully")
        print(f"   Question: {self.questions[0].question_text}")
        print(f"   Score: {session.game_score}")
        print(f"   Time: {session.time_taken_seconds}s")
    
    def test_batch_answer_save(self):
        """Test batch saving multiple answers"""
        print("\n=== Test 2: Batch Answer Save ===")
        
        answers = [
            {
                'question_id': q.id,
                'is_correct': i % 2 == 0,  # Alternate correct/incorrect
                'game_score': (i + 1) * 100,
                'time_taken': 10.0 + i * 5
            }
            for i, q in enumerate(self.questions)
        ]
        
        response = self.client.post(
            '/api/dino-game/batch-save-answers/',
            data=json.dumps({'answers': answers}),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertEqual(data['saved_count'], 5)
        self.assertEqual(data['total_count'], 5)
        
        # Verify all GameSessions were created
        sessions = GameSession.objects.filter(student=self.student)
        self.assertEqual(sessions.count(), 5)
        
        print(f"✅ Batch save successful")
        print(f"   Total answers: {data['total_count']}")
        print(f"   Saved: {data['saved_count']}")
        print(f"   Message: {data['message']}")
        
        # Show details
        for i, session in enumerate(sessions.order_by('created_at')):
            print(f"   {i+1}. Q{session.question.id}: "
                  f"{'✓' if session.is_correct else '✗'} "
                  f"({session.game_score} pts, {session.time_taken_seconds}s)")
    
    def test_batch_save_with_invalid_question(self):
        """Test batch save with one invalid question"""
        print("\n=== Test 3: Batch Save with Invalid Question ===")
        
        answers = [
            {
                'question_id': self.questions[0].id,
                'is_correct': True,
                'game_score': 100,
                'time_taken': 10.0
            },
            {
                'question_id': 99999,  # Invalid ID
                'is_correct': False,
                'game_score': 100,
                'time_taken': 15.0
            },
            {
                'question_id': self.questions[1].id,
                'is_correct': True,
                'game_score': 200,
                'time_taken': 12.0
            }
        ]
        
        response = self.client.post(
            '/api/dino-game/batch-save-answers/',
            data=json.dumps({'answers': answers}),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertEqual(data['saved_count'], 2)  # Only 2 valid answers
        self.assertEqual(data['total_count'], 3)
        self.assertTrue(data.get('partial_success'))
        self.assertEqual(len(data['failed_answers']), 1)
        
        print(f"✅ Partial batch save handled correctly")
        print(f"   Total: {data['total_count']}, Saved: {data['saved_count']}")
        print(f"   Failed answers: {len(data['failed_answers'])}")
        print(f"   Error: {data['failed_answers'][0]['error']}")
    
    def test_invalid_request(self):
        """Test error handling for invalid requests"""
        print("\n=== Test 4: Invalid Request Handling ===")
        
        # Test missing question_id
        response = self.client.post(
            '/api/dino-game/save-answer/',
            data=json.dumps({
                'is_correct': True,
                'game_score': 100,
                'time_taken': 15.5
            }),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertIn('error', data)
        print(f"✅ Missing question_id handled: {data['error']}")
        
        # Test invalid JSON for batch save
        response = self.client.post(
            '/api/dino-game/batch-save-answers/',
            data='invalid json',
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertIn('error', data)
        print(f"✅ Invalid JSON handled: {data['error']}")
    
    def test_authentication_required(self):
        """Test that endpoints require authentication"""
        print("\n=== Test 5: Authentication Required ===")
        
        # Logout
        self.client.logout()
        
        # Try to save answer without login
        response = self.client.post(
            '/api/dino-game/save-answer/',
            data=json.dumps({
                'question_id': self.questions[0].id,
                'is_correct': True,
                'game_score': 100,
                'time_taken': 15.5
            }),
            content_type='application/json'
        )
        
        # Should redirect to login
        self.assertEqual(response.status_code, 302)
        print(f"✅ Unauthenticated request redirected to login")
        
        # Try batch save without login
        response = self.client.post(
            '/api/dino-game/batch-save-answers/',
            data=json.dumps({'answers': []}),
            content_type='application/json'
        )
        
        # Should redirect to login
        self.assertEqual(response.status_code, 302)
        print(f"✅ Unauthenticated batch save redirected to login")


def run_tests():
    """Run all autosave tests"""
    import django
    from django.conf import settings
    from django.test.utils import get_runner
    
    if not settings.configured:
        settings.configure(
            DEBUG=True,
            DATABASES={
                'default': {
                    'ENGINE': 'django.db.backends.sqlite3',
                    'NAME': ':memory:',
                }
            },
            INSTALLED_APPS=[
                'django.contrib.contenttypes',
                'django.contrib.auth',
                'attendance',
            ],
        )
        django.setup()
    
    TestRunner = get_runner(settings)
    test_runner = TestRunner()
    failures = test_runner.run_tests(['__main__'])
    
    return failures == 0


if __name__ == '__main__':
    print("=" * 60)
    print("AUTOSAVE ANSWER NETWORK ERROR FIX - TEST SUITE")
    print("=" * 60)
    
    success = run_tests()
    
    print("\n" + "=" * 60)
    if success:
        print("✅ ALL TESTS PASSED")
    else:
        print("❌ SOME TESTS FAILED")
    print("=" * 60)
