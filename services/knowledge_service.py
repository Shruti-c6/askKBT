import logging
from config import Config
from models import KnowledgeChunk, KnowledgeDocument, db
from services.document_processor import chunk_text
from services.vector_store import vector_store

logger = logging.getLogger(__name__)


def sync_document_chunks(doc: KnowledgeDocument) -> int:
    """(Re)generate KnowledgeChunk rows for a single KnowledgeDocument."""
    KnowledgeChunk.query.filter_by(document_id=doc.id).delete()
    chunks = chunk_text(doc.content, chunk_size=Config.CHUNK_SIZE, overlap=Config.CHUNK_OVERLAP)
    for idx, text in enumerate(chunks):
        db.session.add(KnowledgeChunk(
            document_id=doc.id,
            chunk_index=idx,
            text=text,
            title=doc.title,
            category=doc.category,
            source_url=doc.source_url,
            is_current=doc.is_current,
        ))
    return len(chunks)


def rebuild_vector_index() -> dict:
    """Rebuild the persistent vector store from all KnowledgeChunk rows in SQLite."""
    rows = (
        db.session.query(KnowledgeChunk, KnowledgeDocument)
        .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
        .order_by(KnowledgeChunk.id.asc())
        .all()
    )
    records = []
    for chunk, doc in rows:
        records.append({
            'chunk_id': chunk.id,
            'document_id': doc.id,
            'title': chunk.title,
            'category': chunk.category,
            'department': doc.department or '',
            'text': chunk.text,
            'source_url': chunk.source_url or '',
            'source_type': doc.source_type,
            'verification_status': doc.verification_status,
            'is_current': doc.is_current,
            'uploaded_by_session': doc.uploaded_by_session,
        })
    stats = vector_store.rebuild(records)
    logger.info('Vector index synchronized: %s', stats)
    return stats
