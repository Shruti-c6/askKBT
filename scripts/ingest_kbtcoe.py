"""
Official KBTCOE Knowledge Base Ingestion Script.

Fetches live public pages from https://kbtcoe.org/, cleans HTML content,
stores structured KnowledgeDocuments & Notices in SQLite with canonical
source URLs, and builds the persistent vector index.

Usage:
    python scripts/ingest_kbtcoe.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from models import KnowledgeDocument, Notice, db  # noqa: E402
from services.knowledge_service import rebuild_vector_index, sync_document_chunks  # noqa: E402
from services.scraper import fetch_official_page  # noqa: E402

OFFICIAL_PAGES = [
    # About & Leadership
    ('About KBTCOE & History', 'about', None, 'https://kbtcoe.org/about/about-ndmvps/', 'verified', True),
    ('Vision and Mission', 'about', None, 'https://kbtcoe.org/vision-and-mission/', 'verified', True),
    ("Principal's Desk", 'about', None, 'https://kbtcoe.org/principals-desk/', 'verified', True),
    ("Vice-Principal's Desk", 'about', None, 'https://kbtcoe.org/about/vice-principals-desk/', 'verified', True),
    ('Administration & Contact Office', 'contact', None, 'https://kbtcoe.org/administration/', 'verified', True),
    # Departments (Official pages)
    ('Computer Engineering Department', 'department', 'Computer Engineering', 'https://kbtcoe.org/computer-department/', 'verified', True),
    ('Mechanical Engineering Department', 'department', 'Mechanical Engineering', 'https://kbtcoe.org/mechanical-department/', 'verified', True),
    ('Information Technology Department', 'department', 'Information Technology', 'https://kbtcoe.org/department-of-information-technology/', 'verified', True),
    ('AI and Data Science Department', 'department', 'Artificial Intelligence & Data Science', 'https://kbtcoe.org/artificial-intelligence-and-data-science-dearprtment/', 'verified', True),
    ('Electronics & Telecommunication (E&TC) Department', 'department', 'E&TC Engineering', 'https://kbtcoe.org/electronics-and-telecommunication-department/', 'verified', True),
    ('Civil Engineering Department', 'department', 'Civil Engineering', 'https://kbtcoe.org/civil-department/', 'verified', True),
    ('Electrical Engineering Department', 'department', 'Electrical Engineering', 'https://kbtcoe.org/electrical-engineering/', 'verified', True),
    ('Instrumentation and Control Engineering Department', 'department', 'Instrumentation & Control', 'https://kbtcoe.org/instrumentation-and-control-department/', 'verified', True),
    ('Automation and Robotics Department', 'department', 'Automation & Robotics', 'https://kbtcoe.org/automation-and-robotics/', 'verified', True),
    ('Master of Business Administration (MBA) Department', 'department', 'MBA', 'https://kbtcoe.org/masters-of-business-administration-2/', 'verified', True),
    ('Applied Sciences & Humanities (First Year Engineering)', 'department', 'Applied Sciences & Humanities', 'https://kbtcoe.org/first-year-engineering/', 'verified', True),
    # Admissions, Programmes, Fees & Scholarships
    ('First Year B.Tech Admission', 'admission', None, 'https://kbtcoe.org/first-year-b-tech-admission-2025-26/', 'needs_verification', True),
    ('Direct Second Year Engineering (DSE) Admission', 'admission', None, 'https://kbtcoe.org/dseadmission/', 'needs_verification', True),
    ('SE / TE / BE Admission Process', 'admission', None, 'https://kbtcoe.org/admission/se-te-be-admission-process/', 'needs_verification', True),
    ('First Year M.Tech Admission', 'admission', None, 'https://kbtcoe.org/admission/m-tech/', 'needs_verification', True),
    ('First Year MBA Admission', 'admission', None, 'https://kbtcoe.org/first-year-mba-admission/', 'needs_verification', True),
    ('PhD Programme Admission', 'programme', None, 'https://kbtcoe.org/phd-admission/', 'needs_verification', True),
    ('Scholarship Section', 'admission', None, 'https://kbtcoe.org/student-corner/scholarship-section/', 'verified', True),
    # Training & Placement
    ('Training and Placement (T&P) Cell', 'placement', None, 'https://kbtcoe.org/t-p-committee/', 'verified', True),
    ('Placement Statistics', 'placement', None, 'https://kbtcoe.org/t-p/placement-statistics/', 'verified', True),
    ('Our Major Recruiters', 'placement', None, 'https://kbtcoe.org/t-p/our-recruiters/', 'verified', True),
    ('Contact Training & Placement Officer (TPO)', 'placement', None, 'https://kbtcoe.org/t-p/contact-tpo/', 'verified', True),
    # Campus Facilities
    ('Central Library', 'facility', None, 'https://kbtcoe.org/library/', 'verified', True),
    ("Girls' Hostel", 'facility', None, 'https://kbtcoe.org/hostel/', 'verified', True),
    ("Boys' Hostel", 'facility', None, 'https://kbtcoe.org/facilities/boys-hostel/', 'verified', True),
    ('Transport Facility', 'facility', None, 'https://kbtcoe.org/facilities/transport-facility/', 'verified', True),
    ('Internet & Wi-Fi Facility', 'facility', None, 'https://kbtcoe.org/internet-facility/', 'verified', True),
    ('Sports & Gymkhana', 'facility', None, 'https://kbtcoe.org/gymkhana/', 'verified', True),
    ('Counselling Facility', 'facility', None, 'https://kbtcoe.org/facilities/counselling/', 'verified', True),
    ('KBTCOE SAP Center', 'facility', None, 'https://kbtcoe.org/sap-center/', 'verified', True),
    # Student Activities, Research & Examinations
    ('NSS Activities', 'activity', None, 'https://kbtcoe.org/nss/', 'verified', True),
    ('ED & Startup Cell', 'activity', None, 'https://kbtcoe.org/ed-cell/ed-start-up-cell/', 'verified', True),
    ('Innovation Cell & NISP', 'activity', None, 'https://kbtcoe.org/innovation-cell-3/', 'verified', True),
    ('Student Achievements', 'activity', None, 'https://kbtcoe.org/student-achievement/', 'verified', True),
    ('Avishkar Research Competition', 'activity', None, 'https://kbtcoe.org/avishkar-competition/', 'verified', True),
    ('Examination Guidelines', 'exam', None, 'https://kbtcoe.org/examination-guidelines/', 'verified', True),
    ('Exam Dates & Timetable', 'exam', None, 'https://kbtcoe.org/exam-dates-timetable/', 'needs_verification', True),
    ('Circulars & Updates', 'notice', None, 'https://kbtcoe.org/circulars-updates/', 'needs_verification', True),
]

# Concise curated facts verified directly from kbtcoe.org search & pages so core Q&A is crisp even if a page uses heavy layout
CURATED_CORE_DOCS = [
    {
        'title': 'KBTCOE Quick Overview & Official Contact',
        'category': 'about',
        'department': None,
        'source_url': 'https://kbtcoe.org/',
        'verification_status': 'verified',
        'content': (
            "Maratha Vidya Prasarak Samaj's Karmaveer Adv. Baburao Ganpatrao Thakare College of Engineering (MVPS's KBTCOE), Nashik "
            "was established in 1999 by Maratha Vidya Prasarak Samaj (founded in 1914). "
            "It is an Autonomous Institute permanently affiliated to Savitribai Phule Pune University (SPPU) and approved by AICTE, New Delhi. "
            "KBTCOE holds NAAC A++ accreditation (2nd cycle) and NBA accreditation for 5 programmes "
            "(Mechanical, Computer, Instrumentation & Control, Civil, and Information Technology). "
            "Official Address: Udoji Maratha Boarding Campus, Near Pumping Station, Gangapur Road, Nashik - 422013, Maharashtra, India. "
            "Official Phone: 0253-2571439 / 0253-2582891. Fax: 0253-2317016. "
            "Official Email: principal@kbtcoe.org. Website: https://kbtcoe.org/. "
            "Note: An older project file (college_info.json) previously listed establishment year 1983 and phone +91 253 2303515 / office@kbtcoe.org; "
            "the official kbtcoe.org website confirms establishment year 1999 and the principal@kbtcoe.org contact details above."
        ),
    },
    {
        'title': 'KBTCOE Academic Programmes Summary (UG, PG & PhD)',
        'category': 'programme',
        'department': None,
        'source_url': 'https://kbtcoe.org/',
        'verification_status': 'verified',
        'content': (
            "Undergraduate (UG - B.Tech / B.E.) Engineering Programmes at KBTCOE: "
            "1. Computer Engineering, 2. Mechanical Engineering, 3. Information Technology, "
            "4. Electronics and Telecommunication Engineering (E&TC), 5. Civil Engineering, "
            "6. Artificial Intelligence and Data Science (AI & DS), 7. Electrical Engineering, "
            "8. Instrumentation and Control Engineering, 9. Automation and Robotics. "
            "Postgraduate (PG) Programmes: Master of Technology (M.Tech) specializations and Master of Business Administration (MBA). "
            "Doctoral (Ph.D.) Research Centres: Computer Engineering, Civil Engineering, Mechanical Engineering (verify current SPPU seat availability on https://kbtcoe.org/phd-admission/). "
            "Applied Sciences & Humanities supports the foundational First Year Engineering curriculum."
        ),
    },
    {
        'title': 'KBTCOE Campus Facilities Summary',
        'category': 'facility',
        'department': None,
        'source_url': 'https://kbtcoe.org/',
        'verification_status': 'verified',
        'content': (
            "Campus Facilities at KBTCOE Nashik include: "
            "Central Library with textbooks, reference books, national/international journals, digital resources, and OPAC search. "
            "Boys' Hostel (G+13 floors, capacity ~576 students, 4 per room, lifts, mess, gym, medical room, TV lounge, fire safety). "
            "Girls' Hostel within walking distance with furnished rooms, mess, reading room, TV room, 24/7 security, and CCTV. "
            "High-speed Internet & Wi-Fi (1.5 Gbps BSNL leased line, 300 Mbps broadband backup, 5.8 GHz RF link across buildings). "
            "Bus Transport Facility covering major Nashik city routes. "
            "Gymkhana & Sports: indoor badminton, gymnasium, rowing ergometer, treadmills, table tennis, chess, carrom, and outdoor cricket/football/basketball/volleyball/lawn tennis. "
            "Additional facilities: department laboratories, MVP ERP, Moodle server, Virtual Labs, Counselling services, Canteen, and KBTCOE SAP Training Center."
        ),
    },
]

SEED_NOTICES = [
    {
        'title': 'SE / TE / BE Admission Process (2026-27)',
        'summary': 'Check official institute notice and guidelines for Second Year, Third Year, and Final Year engineering admission procedures.',
        'category': 'Admission',
        'source_url': 'https://kbtcoe.org/admission/se-te-be-admission-process/',
        'published_label': '2026-27 Cycle',
        'is_current': True,
    },
    {
        'title': 'External Peer Review Report (Autonomous Institute)',
        'summary': 'Published external peer review monitoring report for autonomous institute quality assurance (2024-25).',
        'category': 'Announcement',
        'source_url': 'https://kbtcoe.org/wp-content/uploads/2026/03/Report_External-Peer-Review_2024-25_compressed.pdf',
        'published_label': 'March 2026',
        'is_current': True,
    },
    {
        'title': 'Examination Timetables & Circulars',
        'summary': 'Autonomous exam schedules, controller notifications, and academic calendars are updated on the official Examination Cell portal.',
        'category': 'Exam',
        'source_url': 'https://kbtcoe.org/exam-dates-timetable/',
        'published_label': 'Ongoing',
        'is_current': True,
    },
    {
        'title': 'First Year B.Tech Admission (2025-26 Archive)',
        'summary': 'Previous admission cycle page retained for reference; verify latest 2026-27 CAP schedules on CET Cell Maharashtra and kbtcoe.org.',
        'category': 'Admission',
        'source_url': 'https://kbtcoe.org/first-year-b-tech-admission-2025-26/',
        'published_label': '2025-26 (Reference)',
        'is_current': False,
    },
]


def upsert_document(title, category, department, content, source_url, source_type='official_web', verification_status='verified', is_current=True):
    existing = KnowledgeDocument.query.filter_by(title=title, source_url=source_url).first()
    if existing:
        existing.content = content
        existing.category = category
        existing.department = department
        existing.verification_status = verification_status
        existing.is_current = is_current
        doc = existing
    else:
        doc = KnowledgeDocument(
            title=title,
            category=category,
            department=department,
            content=content,
            source_url=source_url,
            source_type=source_type,
            verification_status=verification_status,
            is_current=is_current,
        )
        db.session.add(doc)
        db.session.flush()
    chunks = sync_document_chunks(doc)
    return chunks


def run_ingestion(fetch_live: bool = True) -> None:
    from app import create_app
    app = create_app(skip_auto_ingest=True)
    with app.app_context():
        total_docs = 0
        total_chunks = 0

        for item in CURATED_CORE_DOCS:
            c = upsert_document(
                title=item['title'],
                category=item['category'],
                department=item['department'],
                content=item['content'],
                source_url=item['source_url'],
                source_type='official_web',
                verification_status=item['verification_status'],
                is_current=True,
            )
            total_docs += 1
            total_chunks += c

        if fetch_live:
            print(f'Fetching {len(OFFICIAL_PAGES)} official pages from https://kbtcoe.org/ ...')
            for title, category, dept, url, status, is_current in OFFICIAL_PAGES:
                page = fetch_official_page(url, timeout=12)
                if page and len(page['text']) >= 120:
                    # Limit single-page dump size to keep index clean & crisp
                    trimmed_text = page['text'][:14000]
                    c = upsert_document(
                        title=title,
                        category=category,
                        department=dept,
                        content=trimmed_text,
                        source_url=page['url'],
                        source_type='official_web',
                        verification_status=status,
                        is_current=is_current,
                    )
                    total_docs += 1
                    total_chunks += c
                    print(f'  [OK] {title} ({len(trimmed_text)} chars, {c} chunks)')
                else:
                    print(f'  [SKIP] {title} -> {url}')

        for n in SEED_NOTICES:
            if not Notice.query.filter_by(title=n['title']).first():
                db.session.add(Notice(**n))

        db.session.commit()
        stats = rebuild_vector_index()
        print(f'\nIngestion complete: {total_docs} docs, {total_chunks} chunks indexed.')
        print(f'Vector store stats: {stats}')


if __name__ == '__main__':
    run_ingestion(fetch_live=True)
