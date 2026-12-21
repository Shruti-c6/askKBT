import logging
import secrets
from pathlib import Path

import bcrypt
from flask import Flask, jsonify, render_template, request
from flask_login import LoginManager

from config import Config
from models import AdminUser, KnowledgeDocument, db
from routes.admin import admin_bp
from routes.api import api_bp
from routes.main import main_bp
from services.knowledge_service import rebuild_vector_index, sync_document_chunks
from services.vector_store import vector_store

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
)
logger = logging.getLogger(__name__)

login_manager = LoginManager()
login_manager.login_view = 'admin.login'
login_manager.login_message_category = 'warning'


@login_manager.user_loader
def load_user(user_id: str):
    return db.session.get(AdminUser, int(user_id))


def _ensure_admin_user() -> None:
    """Bootstrap admin account without hardcoded passwords."""
    if AdminUser.query.first():
        return
    username = Config.ADMIN_USERNAME or 'admin'
    if Config.ADMIN_PASSWORD:
        password = Config.ADMIN_PASSWORD
        source = 'ADMIN_PASSWORD env var'
    else:
        password = secrets.token_urlsafe(12)
        creds_file = Config.DATA_DIR / '.initial_admin_credentials.txt'
        creds_file.write_text(
            f'Initial askKBT Admin Credentials (change or set ADMIN_PASSWORD in .env and delete this file)\n'
            f'Username: {username}\n'
            f'Password: {password}\n',
            encoding='utf-8',
        )
        source = f'auto-generated -> {creds_file}'
        logger.warning('Created initial admin user "%s" (password saved to %s)', username, creds_file)

    pw_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    db.session.add(AdminUser(username=username, password_hash=pw_hash, role='admin'))
    db.session.commit()
    logger.info('Bootstrapped admin user "%s" from %s', username, source)


def _seed_minimal_if_empty() -> None:
    """Ensure the app has valid indexed knowledge even before running the full web scraper."""
    if KnowledgeDocument.query.count() > 0:
        if vector_store.stats()['chunk_count'] == 0:
            rebuild_vector_index()
        return

    from scripts.ingest_kbtcoe import CURATED_CORE_DOCS, SEED_NOTICES
    from models import Notice

    for item in CURATED_CORE_DOCS:
        doc = KnowledgeDocument(
            title=item['title'],
            category=item['category'],
            department=item['department'],
            content=item['content'],
            source_url=item['source_url'],
            source_type='official_web',
            verification_status=item['verification_status'],
            is_current=True,
        )
        db.session.add(doc)
        db.session.flush()
        sync_document_chunks(doc)

    for n in SEED_NOTICES:
        if not Notice.query.filter_by(title=n['title']).first():
            db.session.add(Notice(**n))

    db.session.commit()
    rebuild_vector_index()
    logger.info('Seeded baseline verified KBTCOE knowledge base.')


def create_app(skip_auto_ingest: bool = False) -> Flask:
    Config.ensure_dirs()
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)

    app.register_blueprint(main_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(admin_bp)

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault('X-Content-Type-Options', 'nosniff')
        response.headers.setdefault('X-Frame-Options', 'SAMEORIGIN')
        response.headers.setdefault('Referrer-Policy', 'strict-origin-when-cross-origin')
        response.headers.setdefault('Permissions-Policy', 'microphone=(self)')
        return response

    @app.errorhandler(404)
    def not_found(e):
        if request.path.startswith('/api/'):
            return jsonify({'error': 'Resource not found.'}), 404
        return render_template('404.html'), 404

    @app.errorhandler(413)
    def file_too_large(e):
        return jsonify({'error': 'Uploaded file exceeds the maximum allowed size.'}), 413

    @app.errorhandler(500)
    def internal_error(e):
        logger.exception('Unhandled server error: %s', e)
        if request.path.startswith('/api/'):
            return jsonify({'error': 'Internal server error.'}), 500
        return render_template('500.html'), 500

    with app.app_context():
        db.create_all()
        _ensure_admin_user()
        if not skip_auto_ingest:
            _seed_minimal_if_empty()

    return app


app = create_app()

if __name__ == '__main__':
    app.run(debug=False, host='127.0.0.1', port=5000)
