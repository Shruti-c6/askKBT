import json
import logging
import threading
from pathlib import Path
import joblib
import numpy as np
import requests
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from config import Config

logger = logging.getLogger(__name__)


class VectorStore:
    """
    Persistent hybrid vector index for askKBT RAG.

    - Local mode (default, zero external keys):
      Combines word n-gram TF-IDF vectors (semantic/lexical precision) with
      character n-gram TF-IDF vectors (robust against typos & spelling mistakes).
      All vectors + metadata are persisted inside Config.VECTOR_DIR.
    - Cloud mode (EMBEDDING_PROVIDER=gemini|openai):
      Uses dense embedding vectors from the configured API, stored as float32 numpy arrays.
    """

    def __init__(self, index_dir: Path | None = None) -> None:
        self.index_dir = Path(index_dir or Config.VECTOR_DIR)
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()

        self.meta_path = self.index_dir / 'chunks_meta.json'
        self.word_vec_path = self.index_dir / 'word_vectorizer.joblib'
        self.word_mat_path = self.index_dir / 'word_matrix.joblib'
        self.char_vec_path = self.index_dir / 'char_vectorizer.joblib'
        self.char_mat_path = self.index_dir / 'char_matrix.joblib'
        self.dense_path = self.index_dir / 'dense_embeddings.npy'
        self.info_path = self.index_dir / 'index_info.json'

        self.metadata: list[dict] = []
        self.word_vectorizer: TfidfVectorizer | None = None
        self.word_matrix = None
        self.char_vectorizer: TfidfVectorizer | None = None
        self.char_matrix = None
        self.dense_embeddings: np.ndarray | None = None
        self.embedding_mode: str = 'local-hybrid'

        self.load()

    def _active_embedding_provider(self) -> str:
        provider = Config.EMBEDDING_PROVIDER
        if provider == 'gemini' and Config.GEMINI_API_KEY:
            return 'gemini'
        if provider == 'openai' and Config.OPENAI_API_KEY:
            return 'openai'
        return 'local-hybrid'

    def _embed_cloud(self, texts: list[str], provider: str) -> np.ndarray | None:
        vectors: list[list[float]] = []
        try:
            if provider == 'gemini':
                url = f'https://generativelanguage.googleapis.com/v1beta/models/text-embedding-004:embedContent?key={Config.GEMINI_API_KEY}'
                for text in texts:
                    resp = requests.post(
                        url,
                        json={'content': {'parts': [{'text': text[:4000]}]}},
                        timeout=20,
                    )
                    resp.raise_for_status()
                    vectors.append(resp.json()['embedding']['values'])
                return np.array(vectors, dtype=np.float32)

            if provider == 'openai':
                url = f'{Config.OPENAI_BASE_URL.rstrip("/")}/embeddings'
                headers = {'Authorization': f'Bearer {Config.OPENAI_API_KEY}'}
                batch_size = 64
                for i in range(0, len(texts), batch_size):
                    batch = [t[:4000] for t in texts[i:i + batch_size]]
                    resp = requests.post(
                        url,
                        headers=headers,
                        json={'model': 'text-embedding-3-small', 'input': batch},
                        timeout=30,
                    )
                    resp.raise_for_status()
                    data = sorted(resp.json()['data'], key=lambda d: d['index'])
                    vectors.extend([item['embedding'] for item in data])
                return np.array(vectors, dtype=np.float32)
        except Exception as exc:
            logger.warning('Cloud embedding (%s) failed, falling back to local hybrid vectors: %s', provider, exc)
        return None

    def rebuild(self, chunk_records: list[dict]) -> dict:
        """Rebuild the entire persistent vector store from chunk dictionaries."""
        with self._lock:
            self.metadata = list(chunk_records)
            if not self.metadata:
                self.word_vectorizer = None
                self.word_matrix = None
                self.char_vectorizer = None
                self.char_matrix = None
                self.dense_embeddings = None
                self.embedding_mode = 'local-hybrid'
                self.save()
                return self.stats()

            corpus = [
                f"{rec.get('title', '')}. {rec.get('category', '')}. {rec.get('department', '') or ''}. {rec.get('text', '')}"
                for rec in self.metadata
            ]

            self.word_vectorizer = TfidfVectorizer(
                lowercase=True,
                ngram_range=(1, 2),
                sublinear_tf=True,
                max_features=25000,
                strip_accents='unicode',
            )
            self.word_matrix = self.word_vectorizer.fit_transform(corpus)

            self.char_vectorizer = TfidfVectorizer(
                lowercase=True,
                analyzer='char_wb',
                ngram_range=(3, 5),
                sublinear_tf=True,
                max_features=30000,
            )
            self.char_matrix = self.char_vectorizer.fit_transform(corpus)

            provider = self._active_embedding_provider()
            self.dense_embeddings = None
            self.embedding_mode = 'local-hybrid'
            if provider in ('gemini', 'openai'):
                dense = self._embed_cloud(corpus, provider)
                if dense is not None and len(dense) == len(self.metadata):
                    self.dense_embeddings = dense
                    self.embedding_mode = f'{provider}-dense+hybrid'

            self.save()
            logger.info('Rebuilt vector store with %d chunks (%s)', len(self.metadata), self.embedding_mode)
            return self.stats()

    def save(self) -> None:
        with self._lock:
            self.meta_path.write_text(json.dumps(self.metadata, ensure_ascii=False), encoding='utf-8')
            if self.word_vectorizer is not None and self.word_matrix is not None:
                joblib.dump(self.word_vectorizer, self.word_vec_path)
                joblib.dump(self.word_matrix, self.word_mat_path)
            if self.char_vectorizer is not None and self.char_matrix is not None:
                joblib.dump(self.char_vectorizer, self.char_vec_path)
                joblib.dump(self.char_matrix, self.char_mat_path)
            if self.dense_embeddings is not None:
                np.save(self.dense_path, self.dense_embeddings)
            elif self.dense_path.exists():
                self.dense_path.unlink()
            self.info_path.write_text(json.dumps({
                'chunk_count': len(self.metadata),
                'embedding_mode': self.embedding_mode,
            }, ensure_ascii=False, indent=2), encoding='utf-8')

    def load(self) -> None:
        with self._lock:
            try:
                if self.meta_path.exists():
                    self.metadata = json.loads(self.meta_path.read_text(encoding='utf-8'))
                if self.word_vec_path.exists() and self.word_mat_path.exists():
                    self.word_vectorizer = joblib.load(self.word_vec_path)
                    self.word_matrix = joblib.load(self.word_mat_path)
                if self.char_vec_path.exists() and self.char_mat_path.exists():
                    self.char_vectorizer = joblib.load(self.char_vec_path)
                    self.char_matrix = joblib.load(self.char_mat_path)
                if self.dense_path.exists():
                    self.dense_embeddings = np.load(self.dense_path)
                if self.info_path.exists():
                    info = json.loads(self.info_path.read_text(encoding='utf-8'))
                    self.embedding_mode = info.get('embedding_mode', 'local-hybrid')
            except Exception as exc:
                logger.warning('Could not load existing vector store: %s', exc)
                self.metadata = []

    def search(
        self,
        query: str,
        top_k: int = 5,
        session_id: str | None = None,
        category: str | None = None,
        include_outdated: bool = False,
        only_session_pdfs: bool = False,
        min_score: float = 0.06,
    ) -> list[dict]:
        """Semantic/hybrid search returning ranked chunks with similarity scores."""
        with self._lock:
            if not self.metadata or self.word_vectorizer is None or self.word_matrix is None:
                return []

            word_q = self.word_vectorizer.transform([query])
            word_scores = cosine_similarity(word_q, self.word_matrix).ravel()

            if self.char_vectorizer is not None and self.char_matrix is not None:
                char_q = self.char_vectorizer.transform([query])
                char_scores = cosine_similarity(char_q, self.char_matrix).ravel()
                scores = 0.68 * word_scores + 0.32 * char_scores
            else:
                scores = word_scores

            if self.dense_embeddings is not None:
                provider = self._active_embedding_provider()
                if provider in ('gemini', 'openai'):
                    q_dense = self._embed_cloud([query], provider)
                    if q_dense is not None:
                        dense_scores = cosine_similarity(q_dense, self.dense_embeddings).ravel()
                        scores = 0.60 * dense_scores + 0.40 * scores

            ranked_idx = np.argsort(scores)[::-1]
            results: list[dict] = []
            for idx in ranked_idx:
                score = float(scores[idx])
                if score < min_score and results:
                    break
                rec = self.metadata[idx]

                # Session isolation for user-uploaded PDFs
                doc_session = rec.get('uploaded_by_session')
                if only_session_pdfs:
                    if not session_id or doc_session != session_id:
                        continue
                elif doc_session and doc_session != session_id:
                    continue

                if not include_outdated and not rec.get('is_current', True):
                    continue

                if category and category != 'all' and rec.get('category', '').lower() != category.lower():
                    # Allow user-uploaded PDFs to stay visible in general/pdf queries
                    if not (category == 'pdf' and doc_session == session_id):
                        continue

                if score < min_score:
                    continue

                item = dict(rec)
                item['score'] = round(score, 4)
                results.append(item)
                if len(results) >= top_k:
                    break

            return results

    def stats(self) -> dict:
        with self._lock:
            return {
                'chunk_count': len(self.metadata),
                'embedding_mode': self.embedding_mode,
                'has_dense_embeddings': self.dense_embeddings is not None,
            }


vector_store = VectorStore()
