# AI Interview Simulator - Gemini AI Evaluation Setup

This project uses Google Gemini AI to evaluate interview answers. Follow these steps to get started.

## Prerequisites

- Python 3.8+
- Flask
- PyPDF2
- Google Generative AI library

## Installation

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Get Gemini API Key**
   - Visit: https://makersuite.google.com/app/apikey
   - Click "Get API Key"
   - Create a new API key (free tier available)
   - Copy your API key

3. **Set Environment Variable**
   
   **On Windows (PowerShell):**
   ```powershell
   $env:GEMINI_API_KEY = "your-api-key-here"
   ```
   
   **On Windows (Command Prompt):**
   ```cmd
   set GEMINI_API_KEY=your-api-key-here
   ```
   
   **On Mac/Linux:**
   ```bash
   export GEMINI_API_KEY="your-api-key-here"
   ```

4. **Run the Application**
   ```bash
   python app.py
   ```
   
   The app will start at: http://localhost:5000

## How to Use

1. **Upload Resume**: Upload a PDF resume to detect skills
2. **View Questions**: See interview questions for detected skills
3. **Answer Questions**: Fill in textareas with your answers
4. **Submit Answers**: Submit your answers to see the results
5. **Get AI Evaluation**: Click "Get AI Evaluation" to receive:
   - Score (1-10)
   - Strengths
   - Areas for Improvement
   - Suggestions

## Features

### Skill Detection
- Automatically detects 12 key skills from resume:
  - Python, Java, C++, SQL
  - Flask, Django
  - Machine Learning, Deep Learning
  - TensorFlow, PyTorch
  - Data Structures, Algorithms

### AI-Powered Evaluation
- Uses Google Gemini Pro model
- Evaluates answers on structured rubric
- Provides detailed feedback
- Color-coded score display (Green: 8+, Yellow: 5-7, Red: <5)

### Error Handling
- Graceful API error handling
- User-friendly error messages
- Works offline (shows API key error but app runs)

## Code Structure

### Key Functions in app.py

**evaluate_answer(question, answer)**
- Sends question and answer to Gemini
- Returns structured evaluation with score, strengths, weaknesses, suggestions
- Includes error handling for API failures

**parse_gemini_response(response_text)**
- Parses Gemini's response
- Extracts score and feedback
- Returns dictionary with evaluation components

### Routes

- `/` - Homepage
- `/upload` - Resume upload and skill detection
- `/answer_submission` - Display questions with textareas
- `/submit_answers` - Process and store answers
- `/evaluate_answers` - Get AI evaluation using Gemini

### Templates

- `index.html` - Homepage
- `upload.html` - Resume upload form
- `interview_questions.html` - Display questions
- `answer_submission.html` - Answer form with textareas
- `results.html` - Display submitted answers
- `evaluation_result.html` - Display AI evaluation results

## Beginner-Friendly Features

- Every important line is commented
- Clear variable naming
- Step-by-step error messages
- Session-based data storage
- No complex external dependencies

## Troubleshooting

**"GEMINI_API_KEY environment variable not set"**
- Make sure to set the environment variable before running the app
- Close and reopen terminal after setting the variable

**"Google Generative AI library not installed"**
- Run: `pip install google-generativeai`

**Evaluation takes too long**
- Gemini API is working but may be processing
- Wait a few seconds for response

## Requirements.txt

```
Flask>=3.0,<4.0
PyPDF2>=3.0
google-generativeai>=0.3.0
```

## Support

For issues with:
- **Flask**: https://flask.palletsprojects.com/
- **Gemini API**: https://makersuite.google.com/
- **PyPDF2**: https://github.com/py-pdf/PyPDF2

## License

Educational project - feel free to use and modify!
