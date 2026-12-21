import logging
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import bcrypt
from flask import Blueprint, current_app, flash, jsonify, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import func
from werkzeug.utils import secure_filename

from config import Config
from models import AdminUser, ChatLog, ContactEnquiry, KnowledgeChunk, KnowledgeDocument, Notice, UploadedPDF, db
from services.document_processor import extract_text_from_pdf, is_valid_pdf_bytes
from services.knowledge_service import rebuild_vector_index, sync_document_chunks
from services.llm_service import get_active_llm_provider
from services.rate_limiter import rate_limiter
from services.vector_store import vector_store

logger = logging.getLogger(__name__)
admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


def _client_ip() -> str:
    return (request.headers.get('X-Forwarded-For') or request.remote_addr or 'unknown').split(',')[0].strip()


def _get_csrf_token() -> str:
    token = session.get('admin_csrf')
    if not token:
        token = secrets.token_hex(24)
        session['admin_csrf'] = token
    return token


def _verify_csrf() -> bool:
    expected = session.get('admin_csrf', '')
    supplied = request.form.get('csrf_token') or request.headers.get('X-CSRF-Token') or ''
    return bool(expected) and secrets.compare_digest(expected, supplied)


def _allowed_pdf(filename: str) -> bool:
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS


@admin_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('admin.dashboard'))

    if request.method == 'POST':
        allowed, retry = rate_limiter.is_allowed(
            f'admin_login:{_client_ip()}',
            Config.LOGIN_RATE_LIMIT,
            Config.LOGIN_RATE_WINDOW,
        )
        if not allowed:
            flash(f'Too many login attempts. Try again in {retry} seconds.', 'danger')
            return render_template('admin/login.html', csrf_token=_get_csrf_token()), 429

        if not _verify_csrf():
            flash('Invalid session token. Please refresh and try again.', 'danger')
            return render_template('admin/login.html', csrf_token=_get_csrf_token()), 400

        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        user = AdminUser.query.filter_by(username=username).first()

        if user and bcrypt.checkpw(password.encode('utf-8'), user.password_hash.encode('utf-8')):
            user.last_login_at = datetime.now(timezone.utc)
            db.session.commit()
            login_user(user)
            logger.info('Admin login succeeded for user=%s', username)
            return redirect(url_for('admin.dashboard'))

        logger.warning('Failed admin login attempt for user=%s from %s', username, _client_ip())
        flash('Invalid username or password.', 'danger')

    return render_template('admin/login.html', csrf_token=_get_csrf_token())


@admin_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    if not _verify_csrf():
        return jsonify({'error': 'Invalid CSRF token.'}), 403
    logout_user()
    flash('You have been signed out.', 'info')
    return redirect(url_for('admin.login'))


@admin_bp.route('/')
@login_required
def dashboard():
    since_7d = datetime.now(timezone.utc) - timedelta(days=7)
    total_chats = ChatLog.query.count()
    chats_7d = ChatLog.query.filter(ChatLog.created_at >= since_7d).count()
    avg_rt = db.session.query(func.avg(ChatLog.response_time_ms)).scalar() or 0

    intent_rows = (
        db.session.query(ChatLog.intent, func.count(ChatLog.id))
        .group_by(ChatLog.intent)
        .order_by(func.count(ChatLog.id).desc())
        .all()
    )
    lang_rows = (
        db.session.query(ChatLog.language, func.count(ChatLog.id))
        .group_by(ChatLog.language)
        .all()
    )

    docs = (
        KnowledgeDocument.query
        .filter(KnowledgeDocument.uploaded_by_session.is_(None))
        .order_by(KnowledgeDocument.updated_at.desc())
        .all()
    )
    notices = Notice.query.order_by(Notice.created_at.desc()).all()
    pdfs = UploadedPDF.query.filter_by(scope='admin').order_by(UploadedPDF.created_at.desc()).all()
    enquiries = ContactEnquiry.query.order_by(ContactEnquiry.created_at.desc()).limit(25).all()
    recent_chats = ChatLog.query.order_by(ChatLog.created_at.desc()).limit(20).all()

    return render_template(
        'admin/dashboard.html',
        csrf_token=_get_csrf_token(),
        stats={
            'docs': len(docs),
            'chunks': KnowledgeChunk.query.count(),
            'notices': len(notices),
            'pdfs': len(pdfs),
            'total_chats': total_chats,
            'chats_7d': chats_7d,
            'avg_rt_ms': int(avg_rt),
            'llm_provider': get_active_llm_provider(),
            'vector': vector_store.stats(),
        },
        intent_rows=intent_rows,
        lang_rows=lang_rows,
        docs=docs,
        notices=notices,
        pdfs=pdfs,
        enquiries=enquiries,
        recent_chats=recent_chats,
    )


@admin_bp.route('/documents/add', methods=['POST'])
@login_required
def add_document():
    if not _verify_csrf():
        flash('Invalid CSRF token.', 'danger')
        return redirect(url_for('admin.dashboard'))

    title = request.form.get('title', '').strip()
    category = request.form.get('category', 'general').strip().lower()
    department = request.form.get('department', '').strip() or None
    source_url = request.form.get('source_url', '').strip() or None
    verification_status = request.form.get('verification_status', 'verified').strip()
    is_current = request.form.get('is_current') == 'on'
    content = request.form.get('content', '').strip()

    if not title or not content:
        flash('Title and content are required.', 'warning')
        return redirect(url_for('admin.dashboard'))

    doc = KnowledgeDocument(
        title=title[:255],
        category=category[:80],
        department=department[:120] if department else None,
        source_url=source_url[:500] if source_url else None,
        source_type='manual',
        verification_status=verification_status,
        is_current=is_current,
        content=content,
    )
    db.session.add(doc)
    db.session.flush()
    chunks = sync_document_chunks(doc)
    db.session.commit()
    rebuild_vector_index()
    flash(f'Added knowledge document "{title}" ({chunks} chunk(s) indexed).', 'success')
    return redirect(url_for('admin.dashboard') + '#knowledge-tab')


@admin_bp.route('/documents/<int:doc_id>/edit', methods=['POST'])
@login_required
def edit_document(doc_id: int):
    if not _verify_csrf():
        flash('Invalid CSRF token.', 'danger')
        return redirect(url_for('admin.dashboard'))

    doc = db.session.get(KnowledgeDocument, doc_id)
    if not doc or doc.uploaded_by_session is not None:
        flash('Document not found.', 'danger')
        return redirect(url_for('admin.dashboard'))

    doc.title = request.form.get('title', doc.title).strip()[:255]
    doc.category = request.form.get('category', doc.category).strip().lower()[:80]
    doc.department = request.form.get('department', '').strip()[:120] or None
    doc.source_url = request.form.get('source_url', '').strip()[:500] or None
    doc.verification_status = request.form.get('verification_status', doc.verification_status).strip()
    doc.is_current = request.form.get('is_current') == 'on'
    new_content = request.form.get('content', '').strip()
    if new_content:
        doc.content = new_content

    chunks = sync_document_chunks(doc)
    db.session.commit()
    rebuild_vector_index()
    flash(f'Updated "{doc.title}" ({chunks} chunk(s) re-indexed).', 'success')
    return redirect(url_for('admin.dashboard') + '#knowledge-tab')


@admin_bp.route('/documents/<int:doc_id>/delete', methods=['POST'])
@login_required
def delete_document(doc_id: int):
    if not _verify_csrf():
        flash('Invalid CSRF token.', 'danger')
        return redirect(url_for('admin.dashboard'))

    doc = db.session.get(KnowledgeDocument, doc_id)
    if doc and doc.uploaded_by_session is None:
        title = doc.title
        db.session.delete(doc)
        db.session.commit()
        rebuild_vector_index()
        flash(f'Deleted document "{title}".', 'info')
    return redirect(url_for('admin.dashboard') + '#knowledge-tab')


@admin_bp.route('/notices/add', methods=['POST'])
@login_required
def add_notice():
    if not _verify_csrf():
        flash('Invalid CSRF token.', 'danger')
        return redirect(url_for('admin.dashboard'))

    title = request.form.get('title', '').strip()
    summary = request.form.get('summary', '').strip()
    category = request.form.get('category', 'Announcement').strip()
    source_url = request.form.get('source_url', '').strip() or None
    published_label = request.form.get('published_label', '').strip() or None
    is_current = request.form.get('is_current') == 'on'

    if not title or not summary:
        flash('Notice title and summary are required.', 'warning')
        return redirect(url_for('admin.dashboard'))

    db.session.add(Notice(
        title=title[:255],
        summary=summary,
        category=category[:60],
        source_url=source_url[:500] if source_url else None,
        published_label=published_label[:80] if published_label else None,
        is_current=is_current,
    ))
    db.session.commit()
    flash(f'Added notice "{title}".', 'success')
    return redirect(url_for('admin.dashboard') + '#notices-tab')


@admin_bp.route('/notices/<int:notice_id>/toggle', methods=['POST'])
@login_required
def toggle_notice(notice_id: int):
    if not _verify_csrf():
        flash('Invalid CSRF token.', 'danger')
        return redirect(url_for('admin.dashboard'))

    notice = db.session.get(Notice, notice_id)
    if notice:
        notice.is_current = not notice.is_current
        db.session.commit()
        flash(f'Updated status for "{notice.title}".', 'info')
    return redirect(url_for('admin.dashboard') + '#notices-tab')


@admin_bp.route('/notices/<int:notice_id>/delete', methods=['POST'])
@login_required
def delete_notice(notice_id: int):
    if not _verify_csrf():
        flash('Invalid CSRF token.', 'danger')
        return redirect(url_for('admin.dashboard'))

    notice = db.session.get(Notice, notice_id)
    if notice:
        db.session.delete(notice)
        db.session.commit()
        flash('Notice deleted.', 'info')
    return redirect(url_for('admin.dashboard') + '#notices-tab')


@admin_bp.route('/upload-pdf', methods=['POST'])
@login_required
def upload_pdf():
    if not _verify_csrf():
        flash('Invalid CSRF token.', 'danger')
        return redirect(url_for('admin.dashboard'))

    f = request.files.get('file')
    if not f or not f.filename or not _allowed_pdf(f.filename):
        flash('Please select a valid PDF file.', 'warning')
        return redirect(url_for('admin.dashboard'))

    header = f.stream.read(8)
    f.stream.seek(0)
    if not is_valid_pdf_bytes(header):
        flash('Invalid PDF file signature.', 'danger')
        return redirect(url_for('admin.dashboard'))

    orig_name = secure_filename(f.filename) or 'college_doc.pdf'
    stored_name = f'admin_{uuid.uuid4().hex}_{orig_name}'
    save_path = Path(current_app.config['UPLOAD_DIR']) / stored_name
    f.save(save_path)

    try:
        text, pages = extract_text_from_pdf(save_path)
    except Exception as exc:
        save_path.unlink(missing_ok=True)
        flash(f'Failed to extract text from PDF: {exc}', 'danger')
        return redirect(url_for('admin.dashboard'))

    if not text or len(text.strip()) < 20:
        save_path.unlink(missing_ok=True)
        flash('No selectable text found in this PDF.', 'warning')
        return redirect(url_for('admin.dashboard'))

    title = request.form.get('title', '').strip() or orig_name
    category = request.form.get('category', 'general').strip().lower()
    source_url = request.form.get('source_url', '').strip() or None

    doc = KnowledgeDocument(
        title=title[:255],
        category=category[:80],
        source_url=source_url[:500] if source_url else None,
        source_type='pdf',
        verification_status='verified',
        is_current=True,
        content=text[:200000],
    )
    db.session.add(doc)
    db.session.flush()
    chunks = sync_document_chunks(doc)

    db.session.add(UploadedPDF(
        original_name=orig_name,
        stored_name=stored_name,
        file_size=save_path.stat().st_size,
        page_count=pages,
        scope='admin',
        document_id=doc.id,
    ))
    db.session.commit()
    rebuild_vector_index()
    flash(f'Uploaded & indexed PDF "{title}" ({pages} pages, {chunks} chunks).', 'success')
    return redirect(url_for('admin.dashboard') + '#pdfs-tab')


@admin_bp.route('/rebuild-index', methods=['POST'])
@login_required
def rebuild_index():
    if not _verify_csrf():
        flash('Invalid CSRF token.', 'danger')
        return redirect(url_for('admin.dashboard'))

    docs = KnowledgeDocument.query.all()
    for doc in docs:
        sync_document_chunks(doc)
    db.session.commit()
    stats = rebuild_vector_index()
    flash(f"Vector database rebuilt: {stats['chunk_count']} chunks ({stats['embedding_mode']}).", 'success')
    return redirect(url_for('admin.dashboard'))
