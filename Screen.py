import gradio as gr
import requests
import time
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

import os
BASE_API_URL_OCR = os.getenv("BASE_API_URL_OCR", "http://localhost:5020")
BASE_API_URL_LLM = os.getenv("BASE_API_URL_LLM", "http://localhost:5010")

# --- Theme & CSS ---
theme = gr.themes.Soft(
    primary_hue="blue",
    secondary_hue="slate",
    neutral_hue="slate",
    font=[gr.themes.GoogleFont("Inter"), "system-ui", "sans-serif"],
).set(
    block_title_text_weight="600",
    block_label_text_size="12px",
    button_primary_background_fill="#1e40af",
    container_radius="12px",
)

css = """
/* Global Background */
.gradio-container {
    background-color: #f0f4ff !important;
}

/* REMOVE DEFAULT BOXES/BORDERS */
.gradio-container .prose,
.gradio-container .form,
.gradio-container .padded,
.gradio-container .block.padded {
    border: none !important;
    background: transparent !important;
    box-shadow: none !important;
}

/* Header Styling */
.app-header {
    text-align: center;
    padding: 10px 0;
}
/* Eliminate the specific white blank box at the top */
div.stMarkdown.prose:empty,
.gradio-container .block.prose {
    display: none !important;
}
/* Student name input */
.name-input textarea,
.name-input input {
    height: 48px !important;
    border-radius: 14px !important;
    border: 1.5px solid #2563eb !important;
    padding: 12px 14px !important;
    font-size: 14px !important;
    font-weight: 500;
    background: #ffffff !important;
}

/* Focus state */
.name-input textarea:focus,
.name-input input:focus {
    outline: none !important;
    border-color: #1e40af !important;
    box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.2) !important;
}

/* Placeholder text */
.name-input textarea::placeholder,
.name-input input::placeholder {
    color: #94a3b8;
    font-weight: 400;
}


/* Metric Boxes */
.metric-container {
    text-align: center;
    background: white;
    border: 1px solid #cbd5e1;
    border-radius: 12px;
    padding: 20px;
}
.metric-value {
    font-size: 26px;
    font-weight: 700;
    color: #1e3a8a;
    margin: 0;
}
.metric-label {
    font-size: 11px;
    font-weight: 600;
    color: #64748b;
    text-transform: uppercase;
    margin: 0;
}
/* Loading Bar Wrapper */
.loading-wrapper {
    width: 100%;
    margin: 20px auto;
    text-align: center;
}

/* Background track */
.loading-wrapper::before {
    content: "";
    display: block;
    width: 100%;
    height: 10px;
    background: #e5e7eb;
    border-radius: 999px;
    overflow: hidden;
}

/* Moving bar */
.loading-bar {
    height: 10px;
    width: 30%;
    background: linear-gradient(90deg, #2563eb, #1e40af);
    border-radius: 999px;
    animation: loading-move 1.5s infinite ease-in-out;
    margin-top: -10px;
}

/* Animation */
@keyframes loading-move {
    0% { transform: translateX(-100%); }
    50% { transform: translateX(150%); }
    100% { transform: translateX(300%); }
}

.loading-text {
    margin-top: 8px;
    font-weight: 600;
    color: #1e40af;
    font-size: 14px;
}
.submit-btn {
    background-color: #2858f3 !important;
    color: white !important;
    font-weight: 600;
}
/* Q&A Evaluation Blocks */
.qa-block {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 14px;
    padding: 16px;
    margin-bottom: 14px;
}

.qa-title {
    font-weight: 700;
    color: #1e3a8a;
    margin-bottom: 6px;
}

.qa-student {
    color: #0f172a;
    margin-bottom: 4px;
}

.qa-correct {
    color: #15803d;
    font-weight: 600;
}

.qa-divider {
    height: 1px;
    background: #e5e7eb;
    margin: 10px 0;
}

.qa-correct-answer {
    color: #15803d;
    background: #f0fdf4;
    padding: 8px;
    border-radius: 6px;
    margin: 8px 0;
    border-left: 3px solid #15803d;
}

.qa-feedback-negative {
    color: #dc2626;
    background: #fef2f2;
    padding: 8px;
    border-radius: 6px;
    margin: 8px 0;
    border-left: 3px solid #dc2626;
}

.qa-suggestions {
    color: #7c3aed;
    background: #faf5ff;
    padding: 8px;
    border-radius: 6px;
    margin: 8px 0;
    border-left: 3px solid #7c3aed;
}

.qa-error {
    color: #dc2626;
    background: #fef2f2;
    padding: 12px;
    border-radius: 8px;
    font-weight: 600;
}

"""

def calculate_letter_grade(percentage):
    """Convert percentage to letter grade"""
    if percentage >= 95:
        return "A+"
    elif percentage >= 93:
        return "A"
    elif percentage >= 90:
        return "A-"
    elif percentage >= 85:
        return "B+"
    elif percentage >= 83:
        return "B"
    elif percentage >= 80:
        return "B-"
    elif percentage >= 75:
        return "C+"
    elif percentage >= 73:
        return "C"
    elif percentage >= 70:
        return "C-"
    elif percentage >= 65:
        return "D+"
    elif percentage >= 55:
        return "D"
    elif percentage >= 50:
        return "D-"
    else:
        return "F"

# --- OCR Logic ---
def perform_ocr(image_path):
    start = time.time()
    try:
        with open(image_path, "rb") as img:
            res = requests.post(
                f"{BASE_API_URL_OCR}/ocr",
                files={"image": img},
                timeout=15
            )
        duration = round(time.time() - start, 2)
        if res.status_code == 200 and res.json().get("success"):
            text = "\n".join(res.json().get("extracted_text", []))
        else:
            text = "OCR failed."
    except Exception as e:
        duration = round(time.time() - start, 2)
        text = f"Connection Error: {e}"
    return text, duration

def adjust_ocr_text(text):
    try:
        res = requests.post(
            f"{BASE_API_URL_LLM}/llm/adjust_ocr",
            json={"ocr_text": text},
            timeout=15
        )
        if res.status_code == 200 and res.json().get("success"):
            corrected_text = res.json().get("corrected_text", "")
            return corrected_text
    except Exception as e:
        return f"Adjusting OCR failed. error {e}"

def parse_ocr_to_dict(text):
    """
    Parse OCR text into a dictionary of questions or answers.
    Each line is treated as a separate item.
    Returns: dict with integer keys (1, 2, 3, ...) and text values
    """
    if not text or text.startswith("OCR failed") or text.startswith("Connection Error"):
        return {}

    lines = [line.strip() for line in text.split('\n') if line.strip()]
    return {i: line for i, line in enumerate(lines, start=1)}

def build_qa_html(qa_results):
    html = ""
    # Calculate points per question for display
    total_questions = len([r for r in qa_results if 'score' in r or 'error' in r])
    points_per_question = 100 / total_questions if total_questions > 0 else 0

    for i, result in enumerate(qa_results, start=1):
        # Handle error cases
        if 'error' in result:
            html += f"""
            <div class="qa-block">
                <div class="qa-title">Question {i} - Error</div>
                <div class="qa-error">Error: {result['error']}</div>
            </div>
            """
            continue

        score = result.get('score', 0)
        # Calculate actual points for this question: (api_score × points_per_question) / 100
        actual_points = round((score * points_per_question) / 100, 1)
        question = result.get('question', 'N/A')
        student_answer = result.get('student_answer', 'N/A')
        corrected_answer = result.get('corrected_answer', 'N/A')
        suggestions = result.get('suggestions', '')

        # Color based on score (out of 100)
        score_color = "#15803d" if score >= 70 else "#dc2626" if score < 50 else "#ea580c"

        html += f"""
        <div class="qa-block">
            <div class="qa-title">Question {i} <span style="color: {score_color}; float: right;">{actual_points}/{points_per_question:.1f} pts</span></div>
            <div><strong>Q:</strong> {question}</div>
            <div class="qa-divider"></div>
            <div class="qa-student">
                <strong>Student Answer:</strong> {student_answer}
            </div>
            {f'<div class="qa-correct-answer"><strong>✓ Correct answer:</strong> {corrected_answer}</div>' if corrected_answer and score != 0 else ''}
            {f'<div class="qa-feedback-negative"><strong>✗ Correct answer:</strong> {corrected_answer}</div>' if corrected_answer and score == 0 else ''}
            {f'<div class="qa-suggestions"><strong>💡 Suggestions:</strong> {suggestions}</div>' if suggestions and score < 100 else ''}
        </div>
        """
    return html

# --- PDF Generator ---
def generate_pdf(name, score, feedback, qa_results=None):
    path = f"report_{name.replace(' ', '_')}.pdf"
    c = canvas.Canvas(path, pagesize=A4)
    w, h = A4

    # Define margins
    left_margin = 50
    right_margin = 50
    top_margin = 50
    line_height = 14
    max_width = w - left_margin - right_margin

    # Helper function to wrap text
    def wrap_text(text, font_name, font_size, max_width):
        c.setFont(font_name, font_size)
        words = text.split(' ')
        lines = []
        current_line = []

        for word in words:
            test_line = ' '.join(current_line + [word])
            text_width = c.stringWidth(test_line, font_name, font_size)

            if text_width <= max_width:
                current_line.append(word)
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                    current_line = [word]
                else:
                    # Word is too long for a line, force break it
                    lines.append(word)

        if current_line:
            lines.append(' '.join(current_line))

        return lines

    # Title
    c.setFont("Helvetica-Bold", 16)
    c.drawString(left_margin, h - top_margin, "Academic Evaluation Report")

    # Student info
    y_position = h - top_margin - 40
    c.setFont("Helvetica", 11)
    c.drawString(left_margin, y_position, f"Student: {name}")

    y_position -= 20
    c.drawString(left_margin, y_position, f"Score: {score}/100")

    # Questions, Student answers and correct answers
    if qa_results:
        y_position -= 30
        c.setFont("Helvetica-Bold", 12)
        c.drawString(left_margin, y_position, "Questions & Answers:")
        y_position -= 25

        # Calculate points per question
        total_questions = len([r for r in qa_results if 'score' in r or 'error' in r])
        points_per_question = 100 / total_questions if total_questions > 0 else 0

        for i, result in enumerate(qa_results, start=1):
            # Check page break
            if y_position < 100:
                c.showPage()
                y_position = h - top_margin

            # Handle error cases
            if 'error' in result:
                c.setFont("Helvetica-Bold", 11)
                c.drawString(left_margin, y_position, f"Question {i} - Error")
                y_position -= line_height
                c.setFont("Helvetica", 10)
                error_lines = wrap_text(f"Error: {result['error']}", "Helvetica", 10, max_width)
                for line in error_lines:
                    if y_position < 50:
                        c.showPage()
                        y_position = h - top_margin
                    c.drawString(left_margin, y_position, line)
                    y_position -= line_height
                y_position -= 10
                continue

            score_val = result.get('score', 0)
            actual_points = round((score_val * points_per_question) / 100, 1)
            question = result.get('question', 'N/A')
            student_answer = result.get('student_answer', 'N/A')
            corrected_answer = result.get('corrected_answer', 'N/A')
            suggestions = result.get('suggestions', '')

            # Question header with score
            c.setFont("Helvetica-Bold", 11)
            c.drawString(left_margin, y_position, f"Question {i} - {actual_points}/{points_per_question:.1f} pts")
            y_position -= line_height + 2

            # Question text
            c.setFont("Helvetica-Bold", 10)
            c.drawString(left_margin, y_position, "Q:")
            c.setFont("Helvetica", 10)
            q_lines = wrap_text(question, "Helvetica", 10, max_width - 20)
            for line in q_lines:
                if y_position < 50:
                    c.showPage()
                    y_position = h - top_margin
                c.drawString(left_margin + 20, y_position, line)
                y_position -= line_height

            # Student Answer
            y_position -= 5
            if y_position < 50:
                c.showPage()
                y_position = h - top_margin
            c.setFont("Helvetica-Bold", 10)
            c.drawString(left_margin, y_position, "Student Answer:")
            y_position -= line_height
            c.setFont("Helvetica", 10)
            sa_lines = wrap_text(student_answer, "Helvetica", 10, max_width - 20)
            for line in sa_lines:
                if y_position < 50:
                    c.showPage()
                    y_position = h - top_margin
                c.drawString(left_margin + 20, y_position, line)
                y_position -= line_height

            # Correct Answer (if score is not perfect)
            if corrected_answer and score_val < 100:
                y_position -= 5
                if y_position < 50:
                    c.showPage()
                    y_position = h - top_margin
                c.setFont("Helvetica-Bold", 10)
                if score_val == 0:
                    c.setFillColorRGB(0.86, 0.15, 0.15)  # Red for incorrect
                    c.drawString(left_margin, y_position, "✗ Correct Answer:")
                else:
                    c.setFillColorRGB(0.08, 0.5, 0.24)  # Green for partial credit
                    c.drawString(left_margin, y_position, "✓ Correct Answer:")
                y_position -= line_height
                c.setFont("Helvetica", 10)
                c.setFillColorRGB(0, 0, 0)  # Reset to black
                ca_lines = wrap_text(corrected_answer, "Helvetica", 10, max_width - 20)
                for line in ca_lines:
                    if y_position < 50:
                        c.showPage()
                        y_position = h - top_margin
                    c.drawString(left_margin + 20, y_position, line)
                    y_position -= line_height

            # Suggestions (if score is not perfect)
            if suggestions and score_val < 100:
                y_position -= 5
                if y_position < 50:
                    c.showPage()
                    y_position = h - top_margin
                c.setFont("Helvetica-Bold", 10)
                c.setFillColorRGB(0.49, 0.23, 0.93)  # Purple for suggestions
                c.drawString(left_margin, y_position, "💡 Suggestions:")
                y_position -= line_height
                c.setFont("Helvetica", 10)
                c.setFillColorRGB(0, 0, 0)  # Reset to black
                sg_lines = wrap_text(suggestions, "Helvetica", 10, max_width - 20)
                for line in sg_lines:
                    if y_position < 50:
                        c.showPage()
                        y_position = h - top_margin
                    c.drawString(left_margin + 20, y_position, line)
                    y_position -= line_height

            # Spacing between questions
            y_position -= 15

    # y_position -= 30
    # c.setFont("Helvetica-Bold", 12)

    # Evaluation Summary
    y_position -= 40
    c.setFont("Helvetica-Bold", 12)
    c.drawString(left_margin, y_position, "Evaluation Summary:")
    y_position -= 20

    # Process feedback with text wrapping
    for paragraph in feedback.split("\n"):
        if paragraph.strip():  # Only process non-empty lines
            wrapped_lines = wrap_text(paragraph, "Helvetica", 11, max_width)
            for line in wrapped_lines:
                if y_position < 50:  # Start new page if needed
                    c.showPage()
                    y_position = h - top_margin
                    c.setFont("Helvetica", 11)

                c.drawString(left_margin, y_position, line)
                y_position -= line_height
        else:
            # Empty line for spacing
            y_position -= line_height / 2

    c.showPage()
    c.save()
    return path

# --- Submit Handler ---
def handle_submit(name, q_path, a_path, progress=gr.Progress()):
    if not name or not q_path or not a_path:
        raise gr.Error("All fields are required.")

    progress(0.2, desc="Reading question paper...")
    q_text, q_time = perform_ocr(q_path)
    q_text = adjust_ocr_text(q_text)
    questions_dict = parse_ocr_to_dict(q_text)

    progress(0.6, desc="Analyzing student answer...")
    a_text, a_time = perform_ocr(a_path)
    a_text = adjust_ocr_text(a_text)
    answers_dict = parse_ocr_to_dict(a_text)

    progress(0.8, desc="Grading with AI...")
    # Call the LLM API for grading
    qa_results = correct_answer(questions_dict, answers_dict)

    # Calculate overall score and generate feedback
    if qa_results and not any('error' in result for result in qa_results):
        # Calculate points per question (equal distribution adding up to 100)
        total_questions = len([r for r in qa_results if 'score' in r])
        points_per_question = 100 / total_questions if total_questions > 0 else 0

        # Calculate actual score: (api_score × points_per_question) / 100
        total_score = sum(
            (result.get('score', 0) * points_per_question) / 100
            for result in qa_results if 'score' in result
        )
        total_score = round(total_score, 1)  # Round to 1 decimal place
        percentage = round(total_score)  # Since max is 100, percentage is the same as score
        letter_grade = calculate_letter_grade(percentage)

        # Generate comprehensive feedback
        strengths = []
        improvements = []
        all_suggestions = []

        for result in qa_results:
            if result.get('feedback_correct'):
                strengths.append(f"• {result['feedback_correct']}")
            if result.get('feedback_incorrect'):
                improvements.append(f"• {result['feedback_incorrect']}")
            if result.get('suggestions'):
                all_suggestions.append(f"• {result['suggestions']}")

        # send api to get evaluation to get strengths , area for improvements, suggestions
        overall_strengths = ""
        overall_improvements = ""
        overall_suggestions = ""
        try:
            res = requests.post(
                f"{BASE_API_URL_LLM}/student_evaluate",
                json={
                    "strengths": strengths,
                    "improvements": improvements,
                    "suggestions": all_suggestions
                }
            )
            if res.status_code == 200 and res.json().get("success"):
                eval_data = res.json()
                overall_strengths = eval_data.get("overall_strengths", "")
                overall_improvements = eval_data.get("overall_improvements", "")
                overall_suggestions = eval_data.get("overall_suggestions", "")
        except Exception as e:
            print(f"API call error: {e}")
            # Fallback to individual items if API fails
            overall_strengths = "\n".join(strengths) if strengths else ""
            overall_improvements = "\n".join(improvements) if improvements else ""
            overall_suggestions = "\n".join(all_suggestions) if all_suggestions else ""

        # Build feedback text
        feedback = f"Student: {name}\n\n"
        feedback += "📊 Evaluation Summary:\n\n"

        if overall_strengths:
            feedback += "✅ Strengths:\n" + overall_strengths + "\n\n"

        if overall_improvements:
            feedback += "🔄 Areas for Improvement:\n" + overall_improvements + "\n\n"

        if overall_suggestions:
            feedback += "💡 Study Suggestions:\n" + overall_suggestions
    else:
        total_score = 0
        percentage = 0
        letter_grade = "F"
        feedback = f"Student: {name}\n\nError occurred during grading. Please try again."

    qa_html = build_qa_html(qa_results)
    progress(1.0, desc="Complete!")

    return (
        gr.update(visible=False),
        gr.update(visible=True),
        qa_html,
        f"<p class='metric-value'>{total_score}/100</p>",
        f"<p class='metric-value'>{percentage}%</p>",
        f"<p class='metric-value'>{letter_grade}</p>",
        feedback,
        qa_results,
        total_score
    )

def correct_answer(questions,student_answers):
    try:
        results = []

        # Call LLM API for each question-answer pair
        for question_id, question_text in questions.items():
            student_answer = student_answers.get(question_id, "")

            res = requests.post(
                f"{BASE_API_URL_LLM}/llm/correct_answer",
                json={
                    "question": question_text,
                    "student_answer": student_answer,
                },
            )

            if res.status_code == 200:
                result = res.json()
                # Ensure we have the question context in the response
                result['question_id'] = question_id
                result['question'] = question_text
                result['student_answer'] = student_answer
                results.append(result)
            else:
                error_result = {
                    "question_id": question_id,
                    "question": question_text,
                    "student_answer": student_answer,
                    "error": f"API call failed with status {res.status_code}"
                }
                results.append(error_result)

        return results
    except Exception as e:
        return [{"error": str(e)}]

def show_loading():
    return gr.update(visible=True), gr.update(visible=False)

def hide_loading():
    return gr.update(visible=False), gr.update(visible=True)

def export_pdf(name, score, feedback, qa_results):
    file = generate_pdf(name, score, feedback, qa_results)
    return gr.update(value=file, visible=True)

# --- UI Layout ---
with gr.Blocks(title="Grader AI", theme=theme, css=css) as demo:

    gr.HTML("""
        <div class="app-header">
            <h1>AI-Assisted Handwriting Grading Tool</h1>
            <p>AI-powered handwriting analysis for fast, fair, and consistent student assessment.</p>
        </div>
    """)

    loading = gr.HTML(
    """
    <div class="loading-wrapper">
        <div class="loading-bar"></div>
        <p class="loading-text">Analyzing, please wait…</p>
    </div>
    """,
    visible=False
)
    # --- UPLOAD VIEW ---
    with gr.Column(visible=True) as upload_view:
        gr.Markdown("### Student Information")
        name_input = gr.Textbox(show_label=False, placeholder="Enter student full name",elem_classes="name-input")

        gr.Markdown("### Upload Images")
        with gr.Row():
            q_input = gr.Image(label="Question Paper", type="filepath", height=250)
            a_input = gr.Image(label="Student Answer", type="filepath", height=250)

        submit_btn = gr.Button("Analyze Documents", elem_classes="submit-btn")

    # --- RESULT VIEW ---
    with gr.Column(visible=False) as result_view:
        # Hidden state to store qa_results for PDF export
        qa_results_state = gr.State()
        score_state = gr.State()

        with gr.Row():
            with gr.Column(elem_classes="metric-container"):
                score_out = gr.HTML("<p class='metric-value'>--</p>")
                gr.Markdown("<p class='metric-label'>Evaluation Score</p>")
            with gr.Column(elem_classes="metric-container"):
                perc_out = gr.HTML("<p class='metric-value'>--</p>")
                gr.Markdown("<p class='metric-label'>Accuracy Rating</p>")
            with gr.Column(elem_classes="metric-container"):
                grade_out = gr.HTML("<p class='metric-value'>--</p>")
                gr.Markdown("<p class='metric-label'>Grade</p>")

        with gr.Row():
            qa_evaluation_out = gr.HTML()
            feedback_out = gr.TextArea(label="AI Feedback", interactive=False)


        with gr.Row():
            back_btn = gr.Button("← Back", variant="secondary")
            pdf_btn = gr.Button("📄 Download PDF Report", variant="primary")



        pdf_out = gr.File(label="Download Report", visible=False)

    # --- Events ---
    submit_btn.click(
    lambda: (gr.update(visible=True), gr.update(visible=False)),
    outputs=[loading, upload_view]
    ).then(
        handle_submit,
        inputs=[name_input, q_input, a_input],
        outputs=[
            upload_view,
            result_view,
            qa_evaluation_out,
            score_out,
            perc_out,
            grade_out,
            feedback_out,
            qa_results_state,
            score_state
        ]
    ).then(
        lambda: (gr.update(visible=False), gr.update(visible=True)),
        outputs=[loading, result_view]
    )

    pdf_btn.click(
        export_pdf,
        inputs=[name_input, score_state, feedback_out, qa_results_state],
        outputs=pdf_out
    )

    back_btn.click(
        lambda: (gr.update(visible=True), gr.update(visible=False), None, None, ""),
        outputs=[upload_view, result_view, q_input, a_input, name_input]
    )

demo.launch(
    server_name="0.0.0.0",
    server_port=7860,
    theme=theme,
    css=css
)
