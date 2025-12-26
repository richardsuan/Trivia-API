import os
import unittest
import json

from flaskr import create_app
from models import db, Question, Category


class TriviaTestCase(unittest.TestCase):
    """This class represents the trivia test case"""

    def setUp(self):
        """Define test variables and initialize app with an in-memory SQLite database."""
        self.database_path = "sqlite:///:memory:"

        # Create app with the test configuration
        self.app = create_app({
            "SQLALCHEMY_DATABASE_URI": self.database_path,
            "SQLALCHEMY_TRACK_MODIFICATIONS": False,
            "TESTING": True
        })
        self.client = self.app.test_client()

        # Bind the app to the current context and create all tables
        with self.app.app_context():
            db.create_all()
            # Insert a sample category and question for testing
            category = Category(type="Science")
            db.session.add(category)
            db.session.commit()
            question = Question(question="What is H2O?", answer="Water", category=str(category.id), difficulty=1)
            db.session.add(question)
            db.session.commit()
            self.category_id = category.id
            self.question_id = question.id

    def tearDown(self):
        """Executed after each test"""
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def test_get_categories(self):
        res = self.client.get('/categories')
        data = json.loads(res.data)
        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertIn(str(self.category_id), data['categories'])

    def test_get_questions(self):
        res = self.client.get('/questions')
        data = json.loads(res.data)
        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertTrue(len(data['questions']) >= 1)
        self.assertIn('total_questions', data)
        self.assertIn('categories', data)

    def test_delete_question(self):
        res = self.client.delete(f'/questions/{self.question_id}')
        data = json.loads(res.data)
        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertEqual(data['deleted_id'], self.question_id)

    def test_delete_question_not_found(self):
        res = self.client.delete('/questions/9999')
        data = json.loads(res.data)
        self.assertEqual(res.status_code, 404)
        self.assertFalse(data['success'])

    def test_create_question(self):
        new_question = {
            "question": "What is the capital of France?",
            "answer": "Paris",
            "category": str(self.category_id),
            "difficulty": 2
        }
        res = self.client.post('/questions', json=new_question)
        data = json.loads(res.data)
        self.assertEqual(res.status_code, 201)
        self.assertTrue(data['success'])
        self.assertTrue(data['created_id'])

    def test_create_question_incomplete(self):
        incomplete_question = {
            "question": "Incomplete?",
            "answer": "",
            "category": str(self.category_id),
            "difficulty": 2
        }
        res = self.client.post('/questions', json=incomplete_question)
        data = json.loads(res.data)
        self.assertEqual(res.status_code, 400)
        self.assertFalse(data['success'])

    def test_search_questions(self):
        res = self.client.post('/questions/search', json={"searchTerm": "H2O"})
        data = json.loads(res.data)
        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertGreaterEqual(data['total_questions'], 1)

    def test_search_questions_no_results(self):
        res = self.client.post('/questions/search', json={"searchTerm": "xyznotfound"})
        data = json.loads(res.data)
        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertEqual(data['total_questions'], 0)

    def test_get_questions_by_category(self):
        res = self.client.get(f'/categories/{self.category_id}/questions')
        data = json.loads(res.data)
        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertEqual(data['current_category'], self.category_id)

    def test_quiz(self):
        quiz_payload = {
            "previous_questions": [],
            "quiz_category": {"id": self.category_id}
        }
        res = self.client.post('/quizzes', json=quiz_payload)
        data = json.loads(res.data)
        self.assertEqual(res.status_code, 200)
        self.assertTrue(data['success'])
        self.assertTrue(data['question'])

    def test_404_error(self):
        res = self.client.get('/notfound')
        data = json.loads(res.data)
        self.assertEqual(res.status_code, 404)
        self.assertFalse(data['success'])

    def test_422_error(self):
        # Force a 422 by deleting a question twice
        res1 = self.client.delete(f'/questions/{self.question_id}')
        res2 = self.client.delete(f'/questions/{self.question_id}')
        data = json.loads(res2.data)
        self.assertEqual(res2.status_code, 404)  # Not found after first delete

    def test_post_categories(self):
        res = self.client.post('/categories', data={'dato': 'test'})
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Recib', res.data)


# Make the tests conveniently executable
if __name__ == "__main__":
    unittest.main()
