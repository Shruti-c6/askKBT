from flask import Blueprint, render_template, request
from models import KnowledgeDocument, Notice
from services.chatbot_service import get_suggested_questions
from services.college_data import (
    ACTIVITIES,
    ADMISSIONS,
    DEPARTMENTS,
    FACILITIES,
    INSTITUTION,
    PLACEMENTS,
    PROGRAMMES,
    SCHOLARSHIPS,
)
from services.llm_service import get_active_llm_provider
from services.vector_store import vector_store

main_bp = Blueprint('main', __name__)


@main_bp.context_processor
def inject_globals():
    return {
        'institution': INSTITUTION,
        'active_llm_mode': get_active_llm_provider(),
    }


@main_bp.route('/')
def index():
    current_notices = Notice.query.filter_by(is_current=True).order_by(Notice.created_at.desc()).limit(4).all()
    return render_template(
        'index.html',
        departments=DEPARTMENTS[:6],
        facilities=FACILITIES[:4],
        notices=current_notices,
        suggestions=get_suggested_questions('general'),
        vector_stats=vector_store.stats(),
        doc_count=KnowledgeDocument.query.filter(KnowledgeDocument.uploaded_by_session.is_(None)).count(),
    )


@main_bp.route('/about')
def about():
    return render_template('about.html')


@main_bp.route('/departments')
def departments():
    return render_template('departments.html', departments=DEPARTMENTS)


@main_bp.route('/programmes')
def programmes():
    return render_template('programmes.html', programmes=PROGRAMMES, departments=DEPARTMENTS)


@main_bp.route('/admissions')
def admissions():
    return render_template(
        'admissions.html',
        admissions=ADMISSIONS,
        scholarships=SCHOLARSHIPS,
        suggestions=get_suggested_questions('admission'),
    )


@main_bp.route('/placements')
def placements():
    return render_template(
        'placements.html',
        placements=PLACEMENTS,
        suggestions=get_suggested_questions('placement'),
    )


@main_bp.route('/facilities')
def facilities():
    return render_template('facilities.html', facilities=FACILITIES)


@main_bp.route('/activities')
def activities():
    current_notices = Notice.query.filter_by(is_current=True).order_by(Notice.created_at.desc()).all()
    archived_notices = Notice.query.filter_by(is_current=False).order_by(Notice.created_at.desc()).all()
    return render_template(
        'activities.html',
        activities=ACTIVITIES,
        current_notices=current_notices,
        archived_notices=archived_notices,
    )


@main_bp.route('/ask')
def ask_page():
    mode = request.args.get('mode', 'general').lower()
    if mode not in ('general', 'admission', 'department', 'placement', 'pdf'):
        mode = 'general'
    initial_q = request.args.get('q', '').strip()[:300]
    return render_template(
        'chat.html',
        initial_mode=mode,
        initial_query=initial_q,
        suggestions=get_suggested_questions(mode),
        vector_stats=vector_store.stats(),
    )


@main_bp.route('/contact')
def contact():
    return render_template('contact.html')
