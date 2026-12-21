import logging
import re
import requests
from config import Config

logger = logging.getLogger(__name__)

LANG_NAMES = {
    'en': 'English',
    'mr': 'Marathi (मराठी)',
    'hi': 'Hindi (हिंदी)',
}

MODE_INSTRUCTIONS = {
    'general': 'Act as askKBT, the official-style AI assistant for KBTCOE, Nashik. Answer clearly, concisely, and accurately.',
    'admission': 'Act as the KBTCOE Admission Assistant. Focus on procedure, CAP rounds, eligibility criteria, required documents, fees, and scholarships. Highlight dates/fees that may change each academic year and advise verifying on kbtcoe.org.',
    'department': 'Act as the KBTCOE Department Assistant. Focus on programmes, HOD, email, specializations, labs, and research centres.',
    'placement': 'Act as the KBTCOE Placement Assistant. Focus on Training & Placement Cell support, statistics (noting academic year when available), and major recruiters.',
    'pdf': 'Answer strictly from the uploaded PDF document context provided below. If the PDF does not contain the answer, clearly state that.',
}


def get_active_llm_provider() -> str:
    pref = Config.LLM_PROVIDER
    if pref == 'gemini' and Config.GEMINI_API_KEY:
        return 'gemini'
    if pref == 'openai' and Config.OPENAI_API_KEY:
        return 'openai'
    if pref == 'ollama' and Config.OLLAMA_BASE_URL:
        return 'ollama'
    if pref == 'local':
        return 'local-rag'
    # auto-detect available configured provider
    if Config.GEMINI_API_KEY:
        return 'gemini'
    if Config.OPENAI_API_KEY:
        return 'openai'
    if Config.OLLAMA_BASE_URL:
        return 'ollama'
    return 'local-rag'


def _build_system_prompt(language: str, assistant_mode: str) -> str:
    lang_label = LANG_NAMES.get(language, 'English')
    role = MODE_INSTRUCTIONS.get(assistant_mode, MODE_INSTRUCTIONS['general'])
    return (
        f'{role}\n'
        f'Respond in {lang_label} using simple, clear, well-structured formatting (short paragraphs or bullet points).\n'
        'Rules:\n'
        '1. ONLY use facts explicitly present in the Retrieved Context below.\n'
        '2. NEVER invent numbers, fees, faculty names, dates, or contact details.\n'
        '3. If the context does not contain enough information, politely say it needs verification on https://kbtcoe.org/ and ask a clarifying question if helpful.\n'
        '4. Keep answers concise (avoid unnecessarily long walls of text).\n'
        '5. If the user asks a follow-up question, use the conversation history for context.'
    )


def _format_context(chunks: list[dict]) -> str:
    parts = []
    for i, chunk in enumerate(chunks, start=1):
        status = chunk.get('verification_status', 'verified')
        url = chunk.get('source_url') or 'Uploaded Document'
        parts.append(
            f"[Source {i}] {chunk.get('title', 'Document')} "
            f"(Category: {chunk.get('category', 'general')}, Status: {status}, URL: {url})\n"
            f"{chunk.get('text', '')}"
        )
    return '\n\n'.join(parts)


def _call_gemini(system_prompt: str, user_prompt: str, history: list[dict]) -> str | None:
    url = f'https://generativelanguage.googleapis.com/v1beta/models/{Config.GEMINI_MODEL}:generateContent?key={Config.GEMINI_API_KEY}'
    contents = []
    for msg in history[-6:]:
        role = 'user' if msg.get('role') == 'user' else 'model'
        contents.append({'role': role, 'parts': [{'text': msg.get('content', '')[:1200]}]})
    contents.append({'role': 'user', 'parts': [{'text': user_prompt}]})
    payload = {
        'system_instruction': {'parts': [{'text': system_prompt}]},
        'contents': contents,
        'generationConfig': {'temperature': 0.25, 'maxOutputTokens': 700},
    }
    resp = requests.post(url, json=payload, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    return data['candidates'][0]['content']['parts'][0]['text'].strip()


def _call_openai(system_prompt: str, user_prompt: str, history: list[dict]) -> str | None:
    url = f'{Config.OPENAI_BASE_URL.rstrip("/")}/chat/completions'
    messages = [{'role': 'system', 'content': system_prompt}]
    for msg in history[-6:]:
        messages.append({
            'role': 'user' if msg.get('role') == 'user' else 'assistant',
            'content': msg.get('content', '')[:1200],
        })
    messages.append({'role': 'user', 'content': user_prompt})
    resp = requests.post(
        url,
        headers={'Authorization': f'Bearer {Config.OPENAI_API_KEY}', 'Content-Type': 'application/json'},
        json={'model': Config.OPENAI_MODEL, 'messages': messages, 'temperature': 0.25, 'max_tokens': 700},
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()['choices'][0]['message']['content'].strip()


def _call_ollama(system_prompt: str, user_prompt: str, history: list[dict]) -> str | None:
    url = f'{Config.OLLAMA_BASE_URL.rstrip("/")}/api/chat'
    messages = [{'role': 'system', 'content': system_prompt}]
    for msg in history[-6:]:
        messages.append({
            'role': 'user' if msg.get('role') == 'user' else 'assistant',
            'content': msg.get('content', '')[:1200],
        })
    messages.append({'role': 'user', 'content': user_prompt})
    resp = requests.post(url, json={'model': Config.OLLAMA_MODEL, 'messages': messages, 'stream': False}, timeout=45)
    resp.raise_for_status()
    return resp.json()['message']['content'].strip()


def _tokenize(text: str) -> set[str]:
    return {w for w in re.findall(r'[a-z0-9]+', text.lower()) if len(w) > 2}


def _local_rag_synthesize(query: str, chunks: list[dict], language: str, assistant_mode: str) -> str:
    """
    Genuine extractive RAG response builder (no hardcoded Q&A pairs, no hallucination).
    Scores individual sentences across the top retrieved vector chunks against the user's
    query terms, preserving grounded facts and attaching a clear language wrapper.
    """
    if not chunks:
        if language == 'mr':
            return (
                "माफ करा, माझ्याकडे सध्या या प्रश्नासाठी अधिकृत माहिती उपलब्ध नाही. "
                "कृपया अधिकृत संकेतस्थळ https://kbtcoe.org/ पहा किंवा तुमचा प्रश्न थोडा अधिक स्पष्ट करून विचारा."
            )
        if language == 'hi':
            return (
                "क्षमा करें, मेरे पास वर्तमान में इस प्रश्न के लिए आधिकारिक जानकारी उपलब्ध नहीं है। "
                "कृपया आधिकारिक वेबसाइट https://kbtcoe.org/ देखें या अपना प्रश्न थोड़ा और स्पष्ट रूप से पूछें।"
            )
        return (
            "I couldn't find verified information matching that question in the current KBTCOE knowledge base. "
            "Please check the official website (https://kbtcoe.org/) or try rephrasing with specifics like a department name, "
            "admissions, placements, fees, facilities, or contact details."
        )

    query_tokens = _tokenize(query)
    scored_sentences: list[tuple[float, str, str]] = []
    seen_norm: set[str] = set()

    for rank, chunk in enumerate(chunks[:4]):
        chunk_score = float(chunk.get('score', 0.2))
        title = chunk.get('title', 'KBTCOE Info')
        text = chunk.get('text', '')
        raw_lines = re.split(r'(?<=[.!?।])\s+|\n+', text)
        for line in raw_lines:
            cleaned = line.strip(' -•\t')
            if len(cleaned) < 20 or len(cleaned) > 360:
                continue
            norm = re.sub(r'\W+', '', cleaned.lower())
            if norm in seen_norm:
                continue
            seen_norm.add(norm)
            sent_tokens = _tokenize(cleaned)
            overlap = len(query_tokens & sent_tokens)
            # Combine lexical match with vector rank score
            score = overlap * 1.4 + chunk_score * 3.0 - rank * 0.25
            scored_sentences.append((score, cleaned, title))

    scored_sentences.sort(key=lambda x: x[0], reverse=True)
    selected = scored_sentences[:6]

    # If sentence splitter found few items (e.g., dense chunk), fall back to top chunk excerpt
    if not selected:
        top = chunks[0]
        bullets = [f"• {top.get('text', '')[:500].strip()}"]
        heading = top.get('title', 'Retrieved Information')
    else:
        heading = chunks[0].get('title', 'KBTCOE Information')
        bullets = [f"• {s[1]}" for s in selected]

    verification_note = ''
    if any(c.get('verification_status') == 'needs_verification' for c in chunks[:2]):
        verification_note = '\n\n*Note: Some details in this result may change annually — please verify on the official link below.*'

    if language == 'mr':
        prefix = f"अधिकृत KBTCOE माहितीच्या आधारे (**{heading}**):\n"
        suffix = "\n\n*(टीप: पूर्ण मराठी भाषांतरासाठी `.env` मध्ये `GEMINI_API_KEY` किंवा `OPENAI_API_KEY` सेट करा.)*"
    elif language == 'hi':
        prefix = f"आधिकारिक KBTCOE जानकारी के आधार पर (**{heading}**):\n"
        suffix = "\n\n*(नोट: पूर्ण हिंदी उत्तर के लिए `.env` में `GEMINI_API_KEY` या `OPENAI_API_KEY` सेट करें।)*"
    else:
        if assistant_mode == 'pdf':
            prefix = f"From your uploaded PDF (**{heading}**):\n"
        else:
            prefix = f"Based on retrieved KBTCOE sources (**{heading}**):\n"
        suffix = ''

    return f"{prefix}\n" + '\n'.join(bullets) + verification_note + suffix


def generate_rag_answer(
    query: str,
    chunks: list[dict],
    history: list[dict],
    language: str = 'en',
    assistant_mode: str = 'general',
) -> tuple[str, str]:
    """Generate an answer from retrieved RAG context. Returns (answer_text, llm_mode)."""
    provider = get_active_llm_provider()
    if provider == 'local-rag' or not chunks:
        return _local_rag_synthesize(query, chunks, language, assistant_mode), 'local-rag'

    system_prompt = _build_system_prompt(language, assistant_mode)
    context_text = _format_context(chunks)
    user_prompt = (
        f"Retrieved Context:\n{context_text}\n\n"
        f"Student Question:\n{query}\n\n"
        "Answer using only the retrieved context above."
    )
    try:
        if provider == 'gemini':
            ans = _call_gemini(system_prompt, user_prompt, history)
            if ans:
                return ans, f'gemini ({Config.GEMINI_MODEL})'
        elif provider == 'openai':
            ans = _call_openai(system_prompt, user_prompt, history)
            if ans:
                return ans, f'openai ({Config.OPENAI_MODEL})'
        elif provider == 'ollama':
            ans = _call_ollama(system_prompt, user_prompt, history)
            if ans:
                return ans, f'ollama ({Config.OLLAMA_MODEL})'
    except Exception as exc:
        logger.warning('LLM provider %s failed, falling back to local RAG synthesizer: %s', provider, exc)

    return _local_rag_synthesize(query, chunks, language, assistant_mode), 'local-rag (fallback)'
