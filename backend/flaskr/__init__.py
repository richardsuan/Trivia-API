from flask import Flask, request, abort, jsonify
from flask_cors import CORS
import random

from models import setup_db, Question, Category, db

QUESTIONS_PER_PAGE = 10

def create_app(test_config=None):
    # create and configure the app
    app = Flask(__name__)

    if test_config is None:
        setup_db(app)
    else:
        database_path = test_config.get('SQLALCHEMY_DATABASE_URI')
        setup_db(app, database_path=database_path)

    # Set up CORS. Allow '*' for origins.
    CORS(app, resources={r"/*": {"origins": "*"}})

    with app.app_context():
        db.create_all()


    @app.after_request
    def after_request(response):
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization,true')
        response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
        return response

    @app.route('/categories', methods=['GET', 'POST'])
    def categories():
        if request.method == 'POST':
            data = request.form['dato']
            return f'Recibí dato: {data}'
        elif request.method == 'GET':
            categories = Category.query.all()
            categories_dict = {category.id: category.type for category in categories}
            return jsonify({
                'success': True,
                'categories': categories_dict
            })

    @app.route('/questions', methods=['GET', 'POST'])
    def questions():
        if request.method == 'GET':
            page = request.args.get('page', 1, type=int)
            questions_query = Question.query.order_by(Question.id).all()
            start = (page - 1) * QUESTIONS_PER_PAGE
            end = start + QUESTIONS_PER_PAGE
            questions = [q.format() for q in questions_query]
            categories = Category.query.all()
            categories_dict = {category.id: category.type for category in categories}

            return jsonify({
                'success': True,
                'questions': questions[start:end],
                'total_questions': len(questions),
                'categories': categories_dict,
                'current_category': None
            })
        else:  # POST
            data = request.get_json()
            if data and data.get('searchTerm'):
                term = data.get('searchTerm', '')
                results = Question.query.filter(Question.question.ilike(f'%{term}%')).all()
                formatted = [q.format() for q in results]
                return jsonify({
                    'success': True,
                    'questions': formatted,
                    'total_questions': len(formatted),
                    'current_category': None
                })
            required_fields = ['question', 'answer', 'category', 'difficulty']
            if not all(field in data and data[field] for field in required_fields):
                return jsonify({'success': False, 'error': 400, 'message': 'Datos incompletos'}), 400
            try:
                question = Question(
                    question=data['question'],
                    answer=data['answer'],
                    category=data['category'],
                    difficulty=data['difficulty']
                )
                db.session.add(question)
                db.session.commit()
                return jsonify({'success': True, 'created_id': question.id}), 201
            except Exception:
                db.session.rollback()
                return jsonify({'success': False, 'error': 422, 'message': 'No se pudo crear'}), 422

    # Endpoint para eliminar una pregunta por ID
    @app.route('/questions/<int:question_id>', methods=['DELETE'])
    def remove_question(question_id):
        question = Question.query.get(question_id)
        if question is None:
            return jsonify({'success': False, 'error': 404, 'message': 'Pregunta no encontrada'}), 404
        try:
            db.session.delete(question)
            db.session.commit()
            return jsonify({'success': True, 'deleted_id': question_id})
        except Exception:
            db.session.rollback()
            return jsonify({'success': False, 'error': 422, 'message': 'No se pudo eliminar'}), 422

    # Endpoint para buscar preguntas por término
    @app.route('/questions/search', methods=['POST'])
    def find_questions():
        data = request.get_json()
        term = data.get('searchTerm', '')
        results = Question.query.filter(Question.question.ilike(f'%{term}%')).all()
        formatted = [q.format() for q in results]
        return jsonify({
            'success': True,
            'questions': formatted,
            'total_questions': len(formatted),
            'current_category': None
        })

    # Endpoint para obtener preguntas por categoría
    @app.route('/categories/<int:category_id>/questions', methods=['GET'])
    def questions_by_category(category_id):
        questions = Question.query.filter(Question.category == str(category_id)).all()
        formatted = [q.format() for q in questions]
        return jsonify({
            'success': True,
            'questions': formatted,
            'total_questions': len(formatted),
            'current_category': category_id
        })

    # Endpoint para jugar el quiz
    @app.route('/quizzes', methods=['POST'])
    def quiz():
        data = request.get_json()
        prev = data.get('previous_questions', [])
        cat = data.get('quiz_category', {})
        cat_id = cat.get('id', 0)
        if cat_id:
            pool = Question.query.filter(Question.category == str(cat_id), ~Question.id.in_(prev)).all()
        else:
            pool = Question.query.filter(~Question.id.in_(prev)).all()
        selected = random.choice(pool).format() if pool else None
        return jsonify({'success': True, 'question': selected})

    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'success': False, 'error': 404, 'message': 'Recurso no encontrado'}), 404

    @app.errorhandler(422)
    def unprocessable(error):
        return jsonify({'success': False, 'error': 422, 'message': 'Entidad no procesable'}), 422

    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({'success': False, 'error': 400, 'message': 'Solicitud incorrecta'}), 400

    return app

