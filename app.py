from dotenv import load_dotenv

load_dotenv()
from flask import Flask, render_template, request, session, redirect, url_for, flash
from functools import wraps
from werkzeug.utils import secure_filename
from PyPDF2 import PdfReader
import os
import re
import json

# Import Google Generative AI for Gemini integration.
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

# Create a Flask application instance.
app = Flask(__name__)

# Set a secret key for session encryption. This is required to use Flask sessions.
# In production, use a strong random key from environment variables.
app.config['SECRET_KEY'] = 'your-secret-key-change-this-in-production'

# Set the folder where uploaded PDFs will be saved.
app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'uploads')

# Make sure the uploads folder exists before saving files.
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Only allow files with a .pdf extension.
app.config['ALLOWED_EXTENSIONS'] = {'pdf'}

# Define the skill keywords we want to search for.
skills_list = [
    'Python',
    'Java',
    'C++',
    'SQL',
    'Flask',
    'Django',
    'Machine Learning',
    'Deep Learning',
    'TensorFlow',
    'PyTorch',
    'Data Structures',
    'Algorithms',
]

# Dictionary mapping each skill to a list of interview questions.
questions_database = {
    'Python': [
        'What is the difference between list and tuple?',
        'Explain decorators in Python.',
        'What are lambda functions?',
        'Explain the GIL (Global Interpreter Lock).',
    ],
    'Java': [
        'What is the difference between abstract class and interface?',
        'Explain the concept of inheritance.',
        'What are access modifiers in Java?',
        'Explain exception handling in Java.',
    ],
    'C++': [
        'What is the difference between pointers and references?',
        'Explain virtual functions in C++.',
        'What is memory management in C++?',
        'Explain templates in C++.',
    ],
    'SQL': [
        'What is a JOIN? Explain different types.',
        'Difference between DELETE and TRUNCATE?',
        'What are indexes in databases?',
        'Explain normalization in databases.',
    ],
    'Flask': [
        'What is a Flask blueprint?',
        'How do you handle routing in Flask?',
        'Explain middleware in Flask.',
        'How do you handle form data in Flask?',
    ],
    'Django': [
        'Explain the MTV architecture of Django.',
        'What is a Django ORM?',
        'How do you create models in Django?',
        'What are Django migrations?',
    ],
    'Machine Learning': [
        'What is supervised learning?',
        'Explain the difference between classification and regression.',
        'What is overfitting?',
        'Explain cross-validation.',
    ],
    'Deep Learning': [
        'What is a neural network?',
        'Explain the backpropagation algorithm.',
        'What are activation functions?',
        'Explain the difference between CNN and RNN.',
    ],
    'TensorFlow': [
        'What is a tensor in TensorFlow?',
        'How do you create a simple neural network in TensorFlow?',
        'Explain the difference between eager and graph execution.',
        'What is a TensorFlow layer?',
    ],
    'PyTorch': [
        'What is a tensor in PyTorch?',
        'How do you create a neural network in PyTorch?',
        'Explain autograd in PyTorch.',
        'How do you train a model in PyTorch?',
    ],
    'Data Structures': [
        'Explain the difference between array and linked list.',
        'What is a hash table?',
        'Explain binary search trees.',
        'What are stacks and queues?',
    ],
    'Algorithms': [
        'Explain the time complexity of binary search.',
        'What is the difference between merge sort and quick sort?',
        'Explain dynamic programming.',
        'What is a greedy algorithm?',
    ],
}

# Import local models and initialize DB
from models import init_db, create_user, verify_user, get_user_by_id, get_user_by_email, store_evaluation, get_user_evaluation_stats


# Initialize database on startup
init_db()


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('user_id'):
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login', next=request.path))
        return f(*args, **kwargs)
    return decorated_function


def allowed_file(filename):
    # Return True if the file has a valid extension and is a PDF.
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


def detect_skills(text):
    # Search resume text for each predefined skill.
    found_skills = []
    lowercase_text = text.lower()

    for skill in skills_list:
        # Create a regex pattern for the skill name.
        if skill == 'C++':
            pattern = r'c\+\+'
        else:
            pattern = r'\b' + re.escape(skill.lower()) + r'\b'

        if re.search(pattern, lowercase_text):
            found_skills.append(skill)

    return found_skills


def generate_questions(skills):
    # Generate interview questions for each detected skill.
    questions_for_skills = {}

    for skill in skills:
        # Check if the skill exists in the questions database.
        if skill in questions_database:
            questions_for_skills[skill] = questions_database[skill]

    return questions_for_skills


def evaluate_answer(question, answer):
    """
    Use Google Gemini AI to evaluate an interview answer.
    
    Args:
        question (str): The interview question
        answer (str): The user's answer to evaluate
    
    Returns:
        dict: Contains score, strengths, weaknesses, and suggestions
              or error message if evaluation fails
    """
    
    # Check if Gemini API is available.
    if not GEMINI_AVAILABLE:
        return {
            'error': 'Google Generative AI library not installed. Please install it with: pip install google-generativeai'
        }
    
    # Get the API key from environment variables.
    # Set your API key as an environment variable: GEMINI_API_KEY
    api_key = os.getenv('GEMINI_API_KEY')
    
    # If no API key is found, return an error.
    if not api_key:
        return {
            'error': 'GEMINI_API_KEY environment variable not set. Please set it before running the app.'
        }
    
    try:
        # Configure Gemini with the API key.
        genai.configure(api_key=api_key)
        
        # Create the model instance. Use 'gemini-pro' for text-only evaluation.
        model = genai.GenerativeModel('gemini-pro')
        
        # Create a prompt for Gemini to evaluate the answer.
        # We ask for a structured response that we can parse.
        evaluation_prompt = f"""
        Please evaluate the following interview answer on a scale of 1-10.
        
        Question: {question}
        
        Answer: {answer}
        
        Provide your evaluation in the following format (use exactly these labels):
        SCORE: [number between 1-10]
        STRENGTHS: [List key strengths of the answer]
        WEAKNESSES: [List areas for improvement]
        SUGGESTIONS: [Provide specific suggestions to improve the answer]
        
        Be concise but thorough in your feedback.
        """
        
        # Send the prompt to Gemini and get the response.
        response = model.generate_content(evaluation_prompt)
        
        # Get the text response from Gemini.
        response_text = response.text
        
        # Parse the response to extract score, strengths, weaknesses, and suggestions.
        evaluation_result = parse_gemini_response(response_text)
        
        # Return the evaluation result.
        return evaluation_result
    
    except Exception as error:
        # Catch any errors and return a user-friendly error message.
        error_message = str(error)
        print(f'Error calling Gemini API: {error_message}')
        return {
            'error': f'Error evaluating answer: {error_message}'
        }


def parse_gemini_response(response_text):
    """
    Parse the Gemini API response to extract evaluation components.
    
    Args:
        response_text (str): The raw response from Gemini
    
    Returns:
        dict: Parsed evaluation with score, strengths, weaknesses, suggestions
    """
    
    # Initialize the result dictionary with default values.
    result = {
        'score': 'N/A',
        'strengths': 'Not evaluated',
        'weaknesses': 'Not evaluated',
        'suggestions': 'Not evaluated'
    }
    
    try:
        # Split the response by lines for easier parsing.
        lines = response_text.split('\n')
        
        # Iterate through each line to find the evaluation components.
        for line in lines:
            # Check if the line contains the score.
            if line.startswith('SCORE:'):
                # Extract the score value and clean it up.
                score_text = line.replace('SCORE:', '').strip()
                # Try to extract just the number from the text.
                score_value = ''.join(filter(str.isdigit, score_text.split()[0]))
                if score_value:
                    result['score'] = score_value
            
            # Check if the line contains strengths.
            elif line.startswith('STRENGTHS:'):
                result['strengths'] = line.replace('STRENGTHS:', '').strip()
            
            # Check if the line contains weaknesses.
            elif line.startswith('WEAKNESSES:'):
                result['weaknesses'] = line.replace('WEAKNESSES:', '').strip()
            
            # Check if the line contains suggestions.
            elif line.startswith('SUGGESTIONS:'):
                result['suggestions'] = line.replace('SUGGESTIONS:', '').strip()
        
        # Print debug information to the terminal.
        print(f'Parsed evaluation: {result}')
        
        return result
    
    except Exception as error:
        # If parsing fails, return error and raw response.
        print(f'Error parsing response: {str(error)}')
        return {
            'error': 'Error parsing Gemini response',
            'raw_response': response_text
        }


@app.route('/')
def index():
    # Show the homepage with the upload resume button.
    user = None
    if session.get('user_id'):
        user = get_user_by_id(session.get('user_id'))
    return render_template('index.html', user=user)


@app.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    # The upload page supports both showing the form and handling the file upload.
    if request.method == 'POST':
        # request.files stores files sent by the browser.
        if 'resume' not in request.files:
            message = 'No file part was found in the form. Please try again.'
            return render_template('upload.html', message=message)

        file = request.files['resume']

        # If the user submits the form without choosing a file, filename is empty.
        if file.filename == '':
            message = 'No file was selected. Please choose a PDF file.'
            return render_template('upload.html', message=message)

        # Make sure the uploaded file is a PDF by checking the extension.
        if file and allowed_file(file.filename):
            # secure_filename removes unsafe characters from the filename.
            filename = secure_filename(file.filename)

            # Build the full path where the PDF will be stored.
            saved_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)

            # Save the uploaded PDF file to the uploads folder.
            file.save(saved_path)

            # Create a PdfReader object to read the saved PDF file.
            pdf_reader = PdfReader(saved_path)

            # Extract text from every page in the PDF.
            extracted_text = ''
            for page in pdf_reader.pages:
                page_text = page.extract_text() or ''
                extracted_text += page_text + '\n'

            # Find skills mentioned in the extracted resume text.
            detected_skills = detect_skills(extracted_text)

            # Generate interview questions for each detected skill.
            interview_questions = generate_questions(detected_skills)

            # Store the skills and questions in the session so we can access them later.
            # This allows the /answer_submission route to display questions without re-extracting the PDF.
            session['detected_skills'] = detected_skills
            session['interview_questions'] = interview_questions
            session['filename'] = filename

            # Print debug information in the terminal.
            print('Extracted PDF text:')
            print(extracted_text)
            print('Detected skills:')
            print(detected_skills)
            print('Generated questions:')
            print(interview_questions)

            # Render the interview questions page with results.
            return render_template(
                'interview_questions.html',
                filename=filename,
                skills=detected_skills,
                questions=interview_questions,
                total_skills=len(detected_skills),
            )

        # If the file is not a PDF, show an error message.
        message = 'Only PDF files are allowed. Please upload a PDF resume.'
        return render_template('upload.html', message=message)

    # If the request is GET, just show the upload form.
    return render_template('upload.html', message=None)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        email = request.form.get('email')
        password = request.form.get('password')
        if not (full_name and email and password):
            flash('All fields are required.', 'danger')
            return redirect(url_for('register'))
        # Check whether email already exists
        existing = get_user_by_email(email)
        if existing:
            flash('Email already registered. Please login.', 'warning')
            return redirect(url_for('login'))

        # Use create_user; it returns None if insertion fails
        user_id = create_user(full_name, email, password)
        if user_id:
            session['user_id'] = user_id
            flash('Registration successful. Welcome!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Registration failed. Email may already be in use.', 'danger')
            return redirect(url_for('register'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = verify_user(email, password)
        if user:
            session['user_id'] = user['id']
            flash('Logged in successfully.', 'success')
            next_url = request.args.get('next') or url_for('dashboard')
            return redirect(next_url)
        else:
            flash('Invalid credentials.', 'danger')
            return redirect(url_for('login'))

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.pop('user_id', None)
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))


@app.route('/dashboard')
@login_required
def dashboard():
    user = get_user_by_id(session.get('user_id'))
    # Basic dashboard stats: uploaded resumes count, skills detected, questions answered, average score
    stats = get_user_evaluation_stats(user['id'])
    # For uploaded resume count we'll count files in uploads directory
    upload_count = len([f for f in os.listdir(app.config['UPLOAD_FOLDER']) if f.lower().endswith('.pdf')])
    return render_template('dashboard.html', user=user, stats=stats, upload_count=upload_count)


@app.route('/answer_submission', methods=['GET'])
@login_required
def answer_submission():
    # Display the interview questions with textareas for the user to enter their answers.
    # Retrieve the questions and skills from the session (stored during PDF upload).
    detected_skills = session.get('detected_skills', [])
    interview_questions = session.get('interview_questions', {})
    filename = session.get('filename', 'unknown')

    # If no questions are in the session, redirect to upload page.
    if not interview_questions:
        message = 'No interview questions found. Please upload a resume first.'
        return render_template('upload.html', message=message)

    # Render the answer submission template with the questions.
    return render_template(
        'answer_submission.html',
        filename=filename,
        skills=detected_skills,
        questions=interview_questions,
        total_skills=len(detected_skills),
    )


@app.route('/submit_answers', methods=['POST'])
@login_required
def submit_answers():
    # Process the submitted answers from the form.
    # request.form contains all the form fields submitted by the user.

    # Retrieve the questions and skills from the session.
    detected_skills = session.get('detected_skills', [])
    interview_questions = session.get('interview_questions', {})
    filename = session.get('filename', 'unknown')

    # Create a dictionary to store all answers with their corresponding questions.
    answers_with_questions = {}

    # Iterate through each skill and its questions to collect the user's answers.
    for skill in detected_skills:
        # Skip if this skill is not in the questions dictionary.
        if skill not in interview_questions:
            continue

        # Initialize a list for this skill's answers.
        answers_with_questions[skill] = []

        # For each question in this skill, retrieve the user's answer from the form.
        for idx, question in enumerate(interview_questions[skill]):
            # Create a unique field name: skill_0, skill_1, etc.
            field_name = f'{skill}_{idx}'

            # Get the answer from the form (default to empty string if not provided).
            answer = request.form.get(field_name, '')

            # Store the question and answer together.
            answers_with_questions[skill].append({
                'question': question,
                'answer': answer,
            })

    # Print debug information in the terminal.
    print('Submitted answers:')
    print(answers_with_questions)

    # Store answers in session for evaluation.
    # This allows the /evaluate_answers route to access the answers without re-submitting the form.
    session['evaluation_data'] = {
        'answers_with_questions': answers_with_questions,
        'detected_skills': detected_skills,
        'filename': filename,
    }

    # Render the results page with all questions and answers.
    return render_template(
        'results.html',
        filename=filename,
        skills=detected_skills,
        answers_with_questions=answers_with_questions,
    )


@app.route('/evaluate_answers', methods=['GET'])
@login_required
def evaluate_answers():
    # Retrieve the answers and questions from the session.
    # This route processes all submitted answers and evaluates them using Gemini.
    
    # Get answers from the session (stored during /submit_answers).
    session_data = session.get('evaluation_data', {})
    
    # If no evaluation data is stored, redirect to upload page.
    if not session_data:
        return render_template('upload.html', message='No answers to evaluate. Please submit answers first.')
    
    # Extract data from session.
    answers_with_questions = session_data.get('answers_with_questions', {})
    detected_skills = session_data.get('detected_skills', [])
    filename = session_data.get('filename', 'unknown')
    
    # If no data is available, redirect to upload.
    if not answers_with_questions:
        return render_template('upload.html', message='No answers found. Please submit answers first.')
    
    # Create a dictionary to store all evaluations.
    all_evaluations = {}
    
    # Iterate through each skill and evaluate all answers for that skill.
    for skill in detected_skills:
        # Skip if this skill is not in the answers dictionary.
        if skill not in answers_with_questions:
            continue
        
        # Initialize a list for this skill's evaluations.
        all_evaluations[skill] = []
        
        # For each question-answer pair, get AI evaluation.
        for item in answers_with_questions[skill]:
            question = item['question']
            answer = item['answer']
            
            # Call the evaluate_answer function to get AI feedback.
            evaluation = evaluate_answer(question, answer)
            
            # Store the question, answer, and evaluation together.
            all_evaluations[skill].append({
                'question': question,
                'answer': answer,
                'evaluation': evaluation
            })
    
    # Print debug information in the terminal.
    print('All evaluations completed:')
    print(all_evaluations)
    
    # Render the evaluation results page.
    return render_template(
        'evaluation_result.html',
        filename=filename,
        skills=detected_skills,
        all_evaluations=all_evaluations,
    )


if __name__ == '__main__':
    app.run(debug=True)
