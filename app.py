import os
import json
import uuid
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, send_file, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

from database import db, User, ResumeAnalysis
from utils.resume_parser import extract_text_from_file
from ai_analyzer import analyze_resume_with_ai
from pdf_exporter import generate_pdf_report

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'ats-analyzer-secret-key-2024-change-in-prod')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///ats_analyzer.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5MB
app.config['ALLOWED_EXTENSIONS'] = {'pdf', 'docx'}

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db.init_app(app)

login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

# ─── Auth Routes ────────────────────────────────────────────────────────────

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        name     = request.form.get('name', '').strip()
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        if not name or not email or not password:
            flash('All fields are required.', 'danger')
            return render_template('auth/register.html')
        if User.query.filter_by(email=email).first():
            flash('Email already registered. Please log in.', 'warning')
            return redirect(url_for('login'))
        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
            return render_template('auth/register.html')
        user = User(
            name=name,
            email=email,
            password_hash=generate_password_hash(password)
        )
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash(f'Welcome, {name}! Your account is ready.', 'success')
        return redirect(url_for('dashboard'))
    return render_template('auth/register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        remember = request.form.get('remember') == 'on'
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user, remember=remember)
            next_page = request.args.get('next')
            flash(f'Welcome back, {user.name}!', 'success')
            return redirect(next_page or url_for('dashboard'))
        flash('Invalid email or password.', 'danger')
    return render_template('auth/login.html')

@app.route('/logout')

def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

# ─── Main Routes ─────────────────────────────────────────────────────────────

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/dashboard')
@login_required
def dashboard():
    analyses = ResumeAnalysis.query.filter_by(user_id=current_user.id)\
                .order_by(ResumeAnalysis.created_at.desc()).all()
    stats = {
        'total':   len(analyses),
        'avg_score': round(sum(a.ats_score for a in analyses) / len(analyses), 1) if analyses else 0,
        'best_score': max((a.ats_score for a in analyses), default=0),
        'latest': analyses[0].created_at.strftime('%b %d') if analyses else '—',
    }
    return render_template('dashboard.html', analyses=analyses, stats=stats)

@app.route('/analyze', methods=['GET', 'POST'])

def analyze():
    if request.method == 'POST':
        job_role    = request.form.get('job_role', '').strip()
        job_desc    = request.form.get('job_description', '').strip()
        file        = request.files.get('resume')

        if not file or file.filename == '':
            flash('Please select a resume file.', 'danger')
            return render_template('analyze.html')

        if not allowed_file(file.filename):
            flash('Only PDF and DOCX files are supported.', 'danger')
            return render_template('analyze.html')

        filename  = secure_filename(f"{uuid.uuid4().hex}_{file.filename}")
        filepath  = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        try:
            resume_text = extract_text_from_file(filepath)
        except Exception as e:
            os.remove(filepath)
            flash(f'Could not read resume: {str(e)}', 'danger')
            return render_template('analyze.html')

        if len(resume_text.strip()) < 100:
            os.remove(filepath)
            flash('Resume appears to be empty or unreadable. Please try a different file.', 'danger')
            return render_template('analyze.html')

        try:
            result = analyze_resume_with_ai(resume_text, job_role, job_desc)
        except Exception as e:
            os.remove(filepath)
            flash(f'AI analysis failed: {str(e)}', 'danger')
            return render_template('analyze.html')

        analysis = ResumeAnalysis(
            user_id          = current_user.id,
            filename         = file.filename,
            stored_filename  = filename,
            job_role         = job_role or result.get('job_role_recommendation', 'General'),
            ats_score        = result.get('ats_score', 0),
            result_json      = json.dumps(result),
            resume_text      = resume_text[:5000]
        )
        db.session.add(analysis)
        db.session.commit()

        return redirect(url_for('result', analysis_id=analysis.id))

    return render_template('analyze.html')

@app.route('/result/<int:analysis_id>')

def result(analysis_id):
    analysis = ResumeAnalysis.query.filter_by(
        id=analysis_id, user_id=current_user.id
    ).first_or_404()
    data = json.loads(analysis.result_json)
    return render_template('result.html', analysis=analysis, data=data)

@app.route('/history')

def history():
    page     = request.args.get('page', 1, type=int)
    analyses = ResumeAnalysis.query.filter_by(user_id=current_user.id)\
                .order_by(ResumeAnalysis.created_at.desc())\
                .paginate(page=page, per_page=10)
    return render_template('history.html', analyses=analyses)

@app.route('/delete/<int:analysis_id>', methods=['POST'])

def delete_analysis(analysis_id):
    analysis = ResumeAnalysis.query.filter_by(
        id=analysis_id, user_id=current_user.id
    ).first_or_404()
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], analysis.stored_filename)
    if os.path.exists(filepath):
        os.remove(filepath)
    db.session.delete(analysis)
    db.session.commit()
    flash('Analysis deleted.', 'success')
    return redirect(url_for('history'))

@app.route('/export/<int:analysis_id>')

def export_pdf(analysis_id):
    analysis = ResumeAnalysis.query.filter_by(
        id=analysis_id, user_id=current_user.id
    ).first_or_404()
    data     = json.loads(analysis.result_json)
    pdf_path = generate_pdf_report(analysis, data)
    return send_file(pdf_path, as_attachment=True,
                     download_name=f"ATS_Report_{analysis.id}.pdf",
                     mimetype='application/pdf')

@app.route('/api/analysis/<int:analysis_id>')

def api_analysis(analysis_id):
    analysis = ResumeAnalysis.query.filter_by(
        id=analysis_id, user_id=current_user.id
    ).first_or_404()
    return jsonify(json.loads(analysis.result_json))
@app.route('/upload', methods=['POST'])
def upload():
    file = request.files['resume']
    job_role = request.form.get('job_role', '')
    job_desc = request.form.get('job_description', '')

    filepath = save_file(file)

    resume_text = extract_text_from_file(filepath)
    result = analyze_resume_with_ai(resume_text, job_role, job_desc)

    return jsonify(result)
# ─── Error Handlers ──────────────────────────────────────────────────────────

@app.errorhandler(404)
def not_found(e):
     return "Page Not Found", 404

@app.errorhandler(413)
def too_large(e):
    flash('File too large. Maximum size is 5 MB.', 'danger')
    return redirect(url_for('analyze'))

@app.errorhandler(500)
def server_error(e):
    return render_template('errors/500.html'), 500

# ─── Bootstrap ───────────────────────────────────────────────────────────────

with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)