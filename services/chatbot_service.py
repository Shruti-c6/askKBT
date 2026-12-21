import re
import time
from config import Config
from services.llm_service import generate_rag_answer, get_active_llm_provider
from services.vector_store import vector_store

# Common student spelling mistakes & college-specific abbreviations normalized for retrieval
SYNONYM_MAP = {
    'aids': 'artificial intelligence data science ai ds',
    'ai&ds': 'artificial intelligence data science',
    'aiml': 'artificial intelligence data science',
    'cse': 'computer engineering',
    'comp': 'computer engineering',
    'comps': 'computer engineering',
    'mech': 'mechanical engineering',
    'entc': 'electronics and telecommunication engineering',
    'e&tc': 'electronics and telecommunication engineering',
    'extc': 'electronics and telecommunication engineering',
    'instru': 'instrumentation and control engineering',
    'auto': 'automation and robotics',
    'it': 'information technology',
    'tpo': 'training and placement cell recruiters',
    'tnp': 'training and placement cell recruiters',
    'placment': 'placement recruiters package',
    'placements': 'placement recruiters package',
    'salery': 'salary package highest average',
    'salry': 'salary package highest average',
    'admision': 'admission procedure eligibility cap',
    'admisson': 'admission procedure eligibility cap',
    'admisions': 'admission procedure eligibility cap',
    'eligiblity': 'eligibility criteria',
    'elgibility': 'eligibility criteria',
    'scholorship': 'scholarship mahadbt tfws ebc',
    'scholership': 'scholarship mahadbt tfws ebc',
    'hostle': 'hostel boys girls accommodation',
    'libary': 'central library books opac',
    'librery': 'central library books opac',
    'principel': 'principal dr satish devane',
    'princpal': 'principal dr satish devane',
    'calender': 'academic calendar',
    'exam': 'examination cell timetable controller',
    'exams': 'examination cell timetable controller',
    'fee': 'fee structure tuition',
    'fees': 'fee structure tuition',
    'phd': 'phd doctoral research centre',
    'ug': 'undergraduate btech be',
    'pg': 'postgraduate mtech mba',
    'mba': 'master of business administration mba',
    'wifi': 'internet wi-fi leased line',
    'bus': 'transport bus facility',
    'sport': 'sports gymkhana badminton cricket',
    'sports': 'sports gymkhana badminton cricket',
    'club': 'student clubs chapters ieee iste acm sae',
    'clubs': 'student clubs chapters ieee iste acm sae',
    'contact': 'contact address phone email principal',
}

MARATHI_MARKERS = {'आहे', 'कसे', 'कुठे', 'काय', 'माहिती', 'प्रवेश', 'विभाग', 'शुल्क', 'महाविद्यालय', 'बद्दल', 'सांगा', 'करा', 'नाही', 'आणि', 'किती'}
HINDI_MARKERS = {'है', 'हैं', 'कैसे', 'कहाँ', 'क्या', 'जानकारी', 'विभाग', 'शुल्क', 'कॉलेज', 'बारे', 'बताएं', 'बताइए', 'करें', 'नहीं', 'और', 'कितनी', 'कितना'}

ROMAN_MARATHI_WORDS = {'aahe', 'kase', 'kuthe', 'kay', 'mahiti', 'sanga', 'badal', 'kbtcoe', 'kiti', 'mahavidyalaya'}
ROMAN_HINDI_WORDS = {'hai', 'kaise', 'kaha', 'kahan', 'kya', 'jankari', 'batao', 'bataiye', 'baare', 'kitna', 'kitni'}

FOLLOWUP_PATTERNS = re.compile(
    r'\b(it|its|their|them|this|that|there|more|details|also|and what about|same|elaborate|tell me more|who is the hod|what about fees)\b',
    re.I,
)

INTENT_KEYWORDS = {
    'admission': ['admission', 'apply', 'cap', 'eligibility', 'mht-cet', 'jee', 'gate', 'cutoff', 'document', 'dse', 'lateral', 'scholarship', 'mahadbt', 'tfws', 'ebc', 'fee', 'fees', 'tuition'],
    'placement': ['placement', 'recruiter', 'recruiters', 'company', 'companies', 'package', 'lpa', 'tpo', 'internship', 'training', 'job', 'salary'],
    'department': ['department', 'branch', 'hod', 'computer', 'mechanical', 'electrical', 'civil', 'entc', 'telecommunication', 'instrumentation', 'automation', 'robotics', 'information technology', 'ai', 'data science', 'mba', 'applied science', 'faculty'],
    'programme': ['course', 'courses', 'programme', 'program', 'programs', 'ug', 'pg', 'btech', 'mtech', 'phd', 'doctoral', 'degree', 'intake'],
    'facility': ['hostel', 'library', 'wifi', 'internet', 'transport', 'bus', 'gymkhana', 'sport', 'sports', 'lab', 'labs', 'laboratory', 'canteen', 'erp', 'moodle', 'counselling', 'sap', 'infrastructure', 'campus'],
    'activity': ['club', 'clubs', 'nss', 'ieee', 'iste', 'acm', 'sae', 'startup', 'innovation', 'ed cell', 'avishkar', 'event', 'events', 'achievement', 'patent', 'research', 'cultural'],
    'exam': ['exam', 'examination', 'timetable', 'calendar', 'academic calendar', 'controller', 'circular', 'result', 'autonomous'],
    'about': ['about', 'history', 'established', 'founded', 'vision', 'mission', 'principal', 'vice principal', 'naac', 'nba', 'accreditation', 'mvp', 'sppu', 'affiliated'],
    'contact': ['contact', 'address', 'location', 'where', 'phone', 'email', 'fax', 'map', 'reach', 'website', 'number'],
}

GREETING_RE = re.compile(r'^\s*(hi|hello|hey|namaste|namaskar|good morning|good afternoon|good evening|नमस्कार|नमस्ते|हॅलो)\b[!.? ]*$', re.I)
THANKS_RE = re.compile(r'\b(thank you|thanks|thank u|dhanyawad|dhanyavaad|धन्यवाद)\b', re.I)


def detect_language(text: str, explicit_lang: str | None = None) -> str:
    if explicit_lang in ('en', 'mr', 'hi'):
        return explicit_lang
    tokens = set(re.findall(r'[\w\u0900-\u097F]+', text.lower()))
    if re.search(r'[\u0900-\u097F]', text):
        if tokens & MARATHI_MARKERS:
            return 'mr'
        if tokens & HINDI_MARKERS:
            return 'hi'
        return 'mr' if ('ळ' in text or 'च' in text and 'आ' in text) else 'hi'
    if len(tokens & ROMAN_MARATHI_WORDS) >= 2:
        return 'mr'
    if len(tokens & ROMAN_HINDI_WORDS) >= 2:
        return 'hi'
    return 'en'


def normalize_query(text: str) -> str:
    cleaned = re.sub(r'[^\w\s&?\u0900-\u097F-]', ' ', text.lower())
    words = cleaned.split()
    expanded = list(words)
    for w in words:
        if w in SYNONYM_MAP:
            expanded.append(SYNONYM_MAP[w])
    return ' '.join(expanded).strip()


def detect_intent(query: str, assistant_mode: str = 'general') -> str:
    if assistant_mode == 'pdf':
        return 'pdf_chat'
    if GREETING_RE.match(query):
        return 'greeting'
    if THANKS_RE.search(query) and len(query.split()) <= 5:
        return 'thanks'
    q_low = normalize_query(query)
    best_intent = assistant_mode if assistant_mode in ('admission', 'department', 'placement') else 'general'
    best_hits = 0
    for intent, words in INTENT_KEYWORDS.items():
        hits = sum(1 for kw in words if kw in q_low)
        if hits > best_hits:
            best_hits = hits
            best_intent = intent
    return best_intent


def contextualize_query(query: str, history: list[dict]) -> str:
    """Resolve short follow-up questions by appending keywords from the previous user message."""
    if not history:
        return query
    is_short = len(query.split()) <= 6
    if is_short or FOLLOWUP_PATTERNS.search(query):
        prev_user = next((m.get('content', '') for m in reversed(history) if m.get('role') == 'user'), '')
        if prev_user and prev_user.lower() != query.lower():
            return f'{prev_user} {query}'
    return query


def _greeting_response(language: str) -> str:
    if language == 'mr':
        return (
            "नमस्कार! मी **askKBT** आहे — KBTCOE, नाशिकचा AI सहाय्यक. "
            "तुम्ही प्रवेश, विभाग, प्लेसमेंट, शुल्क, शिष्यवृत्ती, वसतिगृह, सुविधा किंवा संपर्क माहिती विचारू शकता."
        )
    if language == 'hi':
        return (
            "नमस्ते! मैं **askKBT** हूँ — KBTCOE, नाशिक का AI सहायक। "
            "आप प्रवेश, विभाग, प्लेसमेंट, शुल्क, छात्रवृत्ति, हॉस्टल, सुविधाओं या संपर्क विवरण के बारे में पूछ सकते हैं।"
        )
    return (
        "Hello! I'm **askKBT**, the AI-powered college assistant for KBTCOE, Nashik. "
        "Ask me anything about departments, programmes, admissions, fees, scholarships, placements, campus facilities, "
        "or upload a college PDF to ask questions about it!"
    )


def _thanks_response(language: str) -> str:
    if language == 'mr':
        return "स्वागत आहे! KBTCOE बद्दल आणखी काही माहिती हवी असल्यास नक्की विचारा."
    if language == 'hi':
        return "आपका स्वागत है! KBTCOE के बारे में कोई और प्रश्न हो तो बेझिझक पूछें।"
    return "You're welcome! Feel free to ask if you have more questions about KBTCOE."


def process_chat_message(
    user_message: str,
    session_id: str,
    history: list[dict] | None = None,
    language: str | None = None,
    assistant_mode: str = 'general',
) -> dict:
    start = time.perf_counter()
    history = history or []
    lang = detect_language(user_message, language)
    intent = detect_intent(user_message, assistant_mode)

    if intent == 'greeting':
        return {
            'response': _greeting_response(lang),
            'intent': intent,
            'language': lang,
            'assistant_mode': assistant_mode,
            'llm_mode': get_active_llm_provider(),
            'sources': [],
            'response_time_ms': int((time.perf_counter() - start) * 1000),
            'suggestions': get_suggested_questions(assistant_mode),
        }

    if intent == 'thanks':
        return {
            'response': _thanks_response(lang),
            'intent': intent,
            'language': lang,
            'assistant_mode': assistant_mode,
            'llm_mode': get_active_llm_provider(),
            'sources': [],
            'response_time_ms': int((time.perf_counter() - start) * 1000),
            'suggestions': get_suggested_questions(assistant_mode),
        }

    contextual_q = contextualize_query(user_message, history)
    retrieval_q = normalize_query(contextual_q)

    only_pdfs = assistant_mode == 'pdf'
    cat_filter = None
    if assistant_mode == 'admission':
        cat_filter = None  # allow cross-category retrieval (fees, scholarships, programmes)
    elif assistant_mode == 'placement':
        cat_filter = 'placement'

    chunks = vector_store.search(
        query=retrieval_q,
        top_k=Config.TOP_K_RESULTS,
        session_id=session_id,
        category=cat_filter,
        only_session_pdfs=only_pdfs,
    )
    # If a narrow category filter yielded too few results, broaden automatically
    if len(chunks) < 2 and cat_filter is not None:
        chunks = vector_store.search(
            query=retrieval_q,
            top_k=Config.TOP_K_RESULTS,
            session_id=session_id,
            category=None,
        )

    answer, llm_mode = generate_rag_answer(
        query=user_message,
        chunks=chunks,
        history=history,
        language=lang,
        assistant_mode=assistant_mode,
    )

    # Deduplicate citations cleanly
    sources = []
    seen_sources = set()
    for ch in chunks:
        key = (ch.get('title'), ch.get('source_url'))
        if key in seen_sources:
            continue
        seen_sources.add(key)
        sources.append({
            'title': ch.get('title', 'KBTCOE Official Page'),
            'category': ch.get('category', 'general'),
            'source_url': ch.get('source_url') or '',
            'score': ch.get('score', 0),
            'verification_status': ch.get('verification_status', 'verified'),
        })
        if len(sources) >= 4:
            break

    elapsed_ms = int((time.perf_counter() - start) * 1000)
    return {
        'response': answer,
        'intent': intent,
        'language': lang,
        'assistant_mode': assistant_mode,
        'llm_mode': llm_mode,
        'sources': sources,
        'response_time_ms': elapsed_ms,
        'suggestions': get_suggested_questions(assistant_mode),
    }


def get_suggested_questions(assistant_mode: str = 'general') -> list[str]:
    by_mode = {
        'admission': [
            'What is the admission procedure for First Year B.Tech?',
            'What are the eligibility criteria for MBA and M.Tech?',
            'What scholarships are available at KBTCOE?',
            'What is the approximate fee structure?',
        ],
        'department': [
            'Tell me about the AI and Data Science department.',
            'Who is the HOD of Computer Engineering?',
            'Which departments offer PhD programmes?',
            'What programmes does Mechanical Engineering offer?',
        ],
        'placement': [
            'What placement opportunities are available?',
            'Who are the major recruiters at KBTCOE?',
            'What are the placement statistics?',
            'What training support does the T&P cell provide?',
        ],
        'pdf': [
            'Summarize the uploaded document.',
            'What are the key dates or deadlines mentioned?',
            'List the eligibility or requirements from this PDF.',
            'What contact details appear in this document?',
        ],
    }
    return by_mode.get(assistant_mode, [
        'What courses are available at KBTCOE?',
        'Tell me about the AI and Data Science department.',
        'What are the admission requirements?',
        'How can I contact the college?',
        'What placement opportunities are available?',
        'What facilities are available on campus?',
    ])
