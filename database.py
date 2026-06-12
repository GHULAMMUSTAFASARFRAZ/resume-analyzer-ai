from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class User(db.Model, UserMixin):
    __tablename__ = 'users'

    id            = db.Column(db.Integer, primary_key=True)
    name          = db.Column(db.String(120), nullable=False)
    email         = db.Column(db.String(180), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)
    analyses      = db.relationship('ResumeAnalysis', backref='user', lazy=True,
                                     cascade='all, delete-orphan')

    def __repr__(self):
        return f'<User {self.email}>'


class ResumeAnalysis(db.Model):
    __tablename__ = 'resume_analyses'

    id              = db.Column(db.Integer, primary_key=True)
    user_id         = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    filename        = db.Column(db.String(260), nullable=False)
    stored_filename = db.Column(db.String(300), nullable=False)
    job_role        = db.Column(db.String(200))
    ats_score       = db.Column(db.Float, default=0.0)
    result_json     = db.Column(db.Text, nullable=False)
    resume_text     = db.Column(db.Text)
    created_at      = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def score_tier(self):
        if self.ats_score >= 80:
            return ('Excellent', 'success')
        elif self.ats_score >= 60:
            return ('Good', 'primary')
        elif self.ats_score >= 40:
            return ('Fair', 'warning')
        return ('Needs Work', 'danger')

    def __repr__(self):
        return f'<ResumeAnalysis id={self.id} score={self.ats_score}>'