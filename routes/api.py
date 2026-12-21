import logging
import secrets
import uuid
from pathlib import Path
from flask import Blueprint, current_app, jsonify, request, session
from werkzeug.utils import secure_filename

from config import Config
from models import ChatLog, ContactEnquiry, KnowledgeDocument, Notice, UploadedPDF, db
from services.chatbot_service import get_suggested_questions, process_chat_message
from services.college_data import DEPARTMENTS, INSTITUTION
from services.document_processor import extract_text_from_pdf, is_valid_pdf_bytes
from services.knowledge_service import rebuild_vector_index, sync_document_chunks
from services.llm_service import get_active_llm_provider
from services.rate_limiter import rate_limiter
from services.vector_store import vector_store

logger = logging.getLogger(__name__)
api_bp = Blueprint('api', __name__)


def _client_ip() -> str:
    return (request.headers.get('X-Forwarded-For') or request.remote_addr or 'unknown').split(',')[0].strip()


def _get_session_id() -> str:
    sid = session.get('askkbt_sid')
    if not sid:
        sid = secrets.token_hex(16)
        session['askkbt_sid'] = sid
    return sid


def _allowed_file(filename: str) -> bool:
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS


@api_bp.route('/chatbot', methods=['POST'])
def legacy_chatbot():
    """Backward-compatible endpoint preserved from original askKBT app.py."""
    return _handle_chat()


@api_bp.route('/api/chat', methods=['POST'])
def chat():
    """Full AI RAG chatbot endpoint with history, modes, language, and citations."""
    return _handle_chat()


def _handle_chat():
    allowed, retry = rate_limiter.is_allowed(
        f'chat:{_client_ip()}',
        Config.CHAT_RATE_LIMIT,
        Config.CHAT_RATE_WINDOW,
    )
    if not allowed:
        return jsonify({
            'error': 'Rate limit exceeded. Please wait before sending more messages.',
            'retry_after': retry,
        }), 429

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({'error': 'Invalid JSON payload.'}), 400

    message = str(payload.get('message', '')).strip()
    if not message:
        return jsonify({'error': 'Message cannot be empty.'}), 400
    if len(message) > 1500:
        return jsonify({'error': 'Message is too long (max 1500 characters).'}), 400

    language = payload.get('language')
    if language not in (None, '', 'auto', 'en', 'mr', 'hi'):
        language = None
    elif language in ('', 'auto'):
        language = None

    assistant_mode = str(payload.get('assistant_mode', 'general')).lower()
    if assistant_mode not in ('general', 'admission', 'department', 'placement', 'pdf'):
        assistant_mode = 'general'

    raw_history = payload.get('history')
    history = []
    if isinstance(raw_history, list):
        for item in raw_history[-8:]:
            if isinstance(item, dict) and item.get('role') in ('user', 'assistant'):
                content = str(item.get('content', '')).strip()
                if content:
                    history.append({'role': item['role'], 'content': content[:1200]})

    sid = _get_session_id()
    result = process_chat_message(
        user_message=message,
        session_id=sid,
        history=history,
        language=language,
        assistant_mode=assistant_mode,
    )

    try:
        top_src = result['sources'][0]['source_url'] if result['sources'] else None
        db.session.add(ChatLog(
            session_id=sid,
            user_message=message,
            bot_response=result['response'],
            intent=result['intent'],
            assistant_mode=assistant_mode,
            language=result['language'],
            llm_mode=result['llm_mode'],
            response_time_ms=result['response_time_ms'],
            top_source_url=top_src,
        ))
        db.session.commit()
    except Exception as exc:
        db.session.rollback()
        logger.warning('Failed to persist ChatLog: %s', exc)

    return jsonify(result)


@api_bp.route('/api/search', methods=['GET'])
def smart_search():
    """Semantic/hybrid search across the KBTCOE vector database."""
    query = str(request.args.get('q', '')).strip()
    if not query:
        return jsonify({'results': [], 'query': ''})
    if len(query) > 300:
        return jsonify({'error': 'Query too long.'}), 400

    category = request.args.get('category', 'all').strip().lower()
    top_k = min(max(request.args.get('limit', 8, type=int), 1), 15)
    sid = _get_session_id()

    hits = vector_store.search(
        query=query,
        top_k=top_k,
        session_id=sid,
        category=None if category == 'all' else category,
        min_score=0.05,
    )
    results = []
    for h in hits:
        snippet = h.get('text', '')
        if len(snippet) > 260:
            snippet = snippet[:257].rstrip() + '...'
        results.append({
            'title': h.get('title'),
            'category': h.get('category'),
            'department': h.get('department'),
            'snippet': snippet,
            'source_url': h.get('source_url'),
            'score': h.get('score'),
            'verification_status': h.get('verification_status'),
        })
    return jsonify({'query': query, 'count': len(results), 'results': results})


@api_bp.route('/api/upload-pdf', methods=['POST'])
def upload_user_pdf():
    """Upload a PDF for session-isolated PDF Chat Q&A."""
    allowed, retry = rate_limiter.is_allowed(
        f'upload:{_client_ip()}',
        Config.UPLOAD_RATE_LIMIT,
        Config.UPLOAD_RATE_WINDOW,
    )
    if not allowed:
        return jsonify({'error': 'Too many uploads. Please try again shortly.', 'retry_after': retry}), 429

    if 'file' not in request.files:
        return jsonify({'error': 'No file part provided.'}), 400
    f = request.files['file']
    if not f.filename or not _allowed_file(f.filename):
        return jsonify({'error': 'Only PDF files (.pdf) are allowed.'}), 400

    header = f.stream.read(8)
    f.stream.seek(0)
    if not is_valid_pdf_bytes(header):
        return jsonify({'error': 'Invalid PDF file signature.'}), 400

    orig_name = secure_filename(f.filename) or 'document.pdf'
    stored_name = f'user_{uuid.uuid4().hex}_{orig_name}'
    save_path = Path(current_app.config['UPLOAD_DIR']) / stored_name
    f.save(save_path)

    file_size = save_path.stat().st_size
    if file_size == 0:
        save_path.unlink(missing_ok=True)
        return jsonify({'error': 'Uploaded file is empty.'}), 400

    try:
        text, page_count = extract_text_from_pdf(save_path)
    except Exception as exc:
        save_path.unlink(missing_ok=True)
        logger.warning('PDF extraction failed: %s', exc)
        return jsonify({'error': 'Could not read text from this PDF. It may be encrypted or corrupted.'}), 400

    if not text or len(text.strip()) < 20:
        save_path.unlink(missing_ok=True)
        return jsonify({'error': 'No selectable text found in this PDF (scanned image PDFs require OCR).'}), 400

    sid = _get_session_id()
    doc = KnowledgeDocument(
        title=f'Uploaded PDF: {orig_name}',
        category='pdf',
        department=None,
        content=text[:150000],
        source_url='',
        source_type='pdf',
        verification_status='user_uploaded',
        is_current=True,
        uploaded_by_session=sid,
    )
    db.session.add(doc)
    db.session.flush()
    chunk_count = sync_document_chunks(doc)

    pdf_rec = UploadedPDF(
        original_name=orig_name,
        stored_name=stored_name,
        file_size=file_size,
        page_count=page_count,
        scope='user',
        session_id=sid,
        document_id=doc.id,
    )
    db.session.add(pdf_rec)
    db.session.commit()
    rebuild_vector_index()

    return jsonify({
        'id': pdf_rec.id,
        'filename': orig_name,
        'pages': page_count,
        'chunks_indexed': chunk_count,
        'size_kb': round(file_size / 1024, 1),
        'message': f'Indexed "{orig_name}" ({page_count} page(s), {chunk_count} chunks). Switch to PDF Chat mode to ask questions about it!',
    }), 201


@api_bp.route('/api/pdfs', methods=['GET'])
def list_user_pdfs():
    sid = _get_session_id()
    pdfs = UploadedPDF.query.filter_by(scope='user', session_id=sid).order_by(UploadedPDF.created_at.desc()).all()
    return jsonify({
        'pdfs': [
            {
                'id': p.id,
                'filename': p.original_name,
                'pages': p.page_count,
                'size_kb': round(p.file_size / 1024, 1),
            }
            for p in pdfs
        ]
    })


@api_bp.route('/api/pdfs/<int:pdf_id>', methods=['DELETE'])
def delete_user_pdf(pdf_id: int):
    sid = _get_session_id()
    pdf_rec = UploadedPDF.query.filter_by(id=pdf_id, scope='user', session_id=sid).first()
    if not pdf_rec:
        return jsonify({'error': 'PDF not found.'}), 404
    if pdf_rec.document_id:
        doc = db.session.get(KnowledgeDocument, pdf_rec.document_id)
        if doc and doc.uploaded_by_session == sid:
            db.session.delete(doc)
    path = Path(current_app.config['UPLOAD_DIR']) / pdf_rec.stored_name
    path.unlink(missing_ok=True)
    db.session.delete(pdf_rec)
    db.session.commit()
    rebuild_vector_index()
    return jsonify({'deleted': True})


@api_bp.route('/api/suggestions', methods=['GET'])
def suggestions():
    mode = request.args.get('mode', 'general').lower()
    return jsonify({'suggestions': get_suggested_questions(mode)})


@api_bp.route('/api/departments', methods=['GET'])
def departments():
    return jsonify({'departments': DEPARTMENTS})


@api_bp.route('/api/notices', methods=['GET'])
def notices():
    include_archived = request.args.get('archived', 'false').lower() == 'true'
    q = Notice.query
    if not include_archived:
        q = q.filter_by(is_current=True)
    rows = q.order_by(Notice.created_at.desc()).all()
    return jsonify({'notices': [n.to_dict() for n in rows]})


@api_bp.route('/api/contact', methods=['POST'])
def submit_contact():
    payload = request.get_json(silent=True) or {}
    name = str(payload.get('name', '')).strip()
    email = str(payload.get('email', '')).strip()
    subject = str(payload.get('subject', '')).strip()
    message = str(payload.get('message', '')).strip()

    if not all([name, email, subject, message]):
        return jsonify({'error': 'All fields are required.'}), 400
    if '@' not in email or '.' not in email:
        return jsonify({'error': 'Please enter a valid email address.'}), 400
    if len(message) > 2500:
        return jsonify({'error': 'Message is too long (max 2500 characters).'}), 400

    db.session.add(ContactEnquiry(name=name[:120], email=email[:160], subject=subject[:200], message=message))
    db.session.commit()
    return jsonify({'success': True, 'message': 'Thank you! Your enquiry has been saved for the portal administrator.'}), 201


@api_bp.route('/api/health', methods=['GET'])
def health():
    return jsonify({
        'status': 'ok',
        'institution': INSTITUTION['short_name'],
        'llm_provider': get_active_llm_provider(),
        'vector_store': vector_store.stats(),
        'documents': KnowledgeDocument.query.filter(KnowledgeDocument.uploaded_by_session.is_(None)).count(),
        'notices': Notice.query.filter_by(is_current=True).count(),
    })
