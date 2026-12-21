from datetime import datetime, timezone
from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AdminUser(UserMixin, db.Model):
    __tablename__ = 'admin_users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(32), nullable=False, default='admin')
    created_at = db.Column(db.DateTime, default=utcnow)
    last_login_at = db.Column(db.DateTime, nullable=True)


class KnowledgeDocument(db.Model):
    __tablename__ = 'knowledge_documents'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    category = db.Column(db.String(80), nullable=False, index=True, default='general')
    department = db.Column(db.String(120), nullable=True, index=True)
    content = db.Column(db.Text, nullable=False)
    source_url = db.Column(db.String(500), nullable=True)
    source_type = db.Column(db.String(40), nullable=False, default='official_web')  # official_web | pdf | manual
    verification_status = db.Column(db.String(40), nullable=False, default='verified')  # verified | needs_verification | outdated
    is_current = db.Column(db.Boolean, nullable=False, default=True)
    uploaded_by_session = db.Column(db.String(120), nullable=True, index=True)  # non-null for temporary user PDF chats
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)

    chunks = db.relationship('KnowledgeChunk', backref='document', lazy=True, cascade='all, delete-orphan')

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'title': self.title,
            'category': self.category,
            'department': self.department,
            'content': self.content,
            'source_url': self.source_url,
            'source_type': self.source_type,
            'verification_status': self.verification_status,
            'is_current': self.is_current,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class KnowledgeChunk(db.Model):
    __tablename__ = 'knowledge_chunks'

    id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.Integer, db.ForeignKey('knowledge_documents.id', ondelete='CASCADE'), nullable=False, index=True)
    chunk_index = db.Column(db.Integer, nullable=False)
    text = db.Column(db.Text, nullable=False)
    title = db.Column(db.String(255), nullable=False)
    category = db.Column(db.String(80), nullable=False)
    source_url = db.Column(db.String(500), nullable=True)
    is_current = db.Column(db.Boolean, nullable=False, default=True)


class Notice(db.Model):
    __tablename__ = 'notices'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    summary = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(60), nullable=False, default='Announcement')  # Admission | Exam | Event | Placement | Announcement
    source_url = db.Column(db.String(500), nullable=True)
    published_label = db.Column(db.String(80), nullable=True)
    is_current = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'title': self.title,
            'summary': self.summary,
            'category': self.category,
            'source_url': self.source_url,
            'published_label': self.published_label,
            'is_current': self.is_current,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class UploadedPDF(db.Model):
    __tablename__ = 'uploaded_pdfs'

    id = db.Column(db.Integer, primary_key=True)
    original_name = db.Column(db.String(255), nullable=False)
    stored_name = db.Column(db.String(255), nullable=False, unique=True)
    file_size = db.Column(db.Integer, nullable=False)
    page_count = db.Column(db.Integer, nullable=False, default=0)
    scope = db.Column(db.String(20), nullable=False, default='admin')  # admin | user
    session_id = db.Column(db.String(120), nullable=True, index=True)
    document_id = db.Column(db.Integer, db.ForeignKey('knowledge_documents.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)


class ChatLog(db.Model):
    __tablename__ = 'chat_logs'

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.String(120), nullable=False, index=True)
    user_message = db.Column(db.Text, nullable=False)
    bot_response = db.Column(db.Text, nullable=False)
    intent = db.Column(db.String(60), nullable=True)
    assistant_mode = db.Column(db.String(40), nullable=True, default='general')
    language = db.Column(db.String(10), nullable=True, default='en')
    llm_mode = db.Column(db.String(40), nullable=True)
    response_time_ms = db.Column(db.Integer, nullable=True)
    top_source_url = db.Column(db.String(500), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, index=True)


class ContactEnquiry(db.Model):
    __tablename__ = 'contact_enquiries'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow)
