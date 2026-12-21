"""
Structured verified metadata for MVPS's KBTCOE, Nashik.
Every entry preserves its canonical official source URL on https://kbtcoe.org/.
Dynamic notices, uploaded documents, and full page text live in SQLite + VectorStore.
"""

INSTITUTION = {
    'name': "Maratha Vidya Prasarak Samaj's Karmaveer Adv. Baburao Ganpatrao Thakare College of Engineering",
    'short_name': 'KBTCOE',
    'parent_trust': 'Maratha Vidya Prasarak (MVP) Samaj (Founded 1914)',
    'established': '1999',
    'status': 'Autonomous Institute',
    'affiliation': 'Savitribai Phule Pune University (SPPU)',
    'approval': 'AICTE, New Delhi',
    'naac': 'NAAC A++ (2nd Cycle)',
    'nba': 'NBA Accredited (5 Programmes)',
    'principal': 'Dr. Satish R. Devane',
    'principal_qual': 'Ph.D., M.E. (Electronics)',
    'principal_email': 'principal@kbtcoe.org',
    'address': 'Udoji Maratha Boarding Campus, Near Pumping Station, Gangapur Road, Nashik - 422013, Maharashtra',
    'phone': '0253-2571439 / 0253-2582891',
    'fax': '0253-2317016',
    'email': 'principal@kbtcoe.org',
    'website': 'https://kbtcoe.org/',
    'vision': (
        'To be internationally accredited, Multidisciplinary, and Multi-collaborative institute '
        'working on technology enabled platform fostering innovations and patents through '
        'state-of-art academic system designed by highly qualified faculty for the development '
        'of common masses at large.'
    ),
    'mission': (
        'To educate and train common masses through undergraduate, post graduate, research programs '
        'by inculcating the values for discipline, quality, transparency and foster career and '
        'professional development for employment thereby contributing to the development of society.'
    ),
    'sources': {
        'home': 'https://kbtcoe.org/',
        'about': 'https://kbtcoe.org/about/about-ndmvps/',
        'vision': 'https://kbtcoe.org/vision-and-mission/',
        'principal': 'https://kbtcoe.org/principals-desk/',
        'administration': 'https://kbtcoe.org/administration/',
    },
}

DEPARTMENTS = [
    {
        'slug': 'ai-data-science',
        'name': 'Artificial Intelligence & Data Science',
        'short': 'AI & DS',
        'icon': 'fa-brain',
        'hod': 'Dr. Vaishali S. Pawar',
        'email': 'hod.aids@kbtcoe.org',
        'programmes': ['UG (B.Tech)'],
        'nba': False,
        'description': 'Curriculum covering machine learning, deep learning, NLP, big data analytics, and intelligent systems.',
        'url': 'https://kbtcoe.org/artificial-intelligence-and-data-science-dearprtment/',
    },
    {
        'slug': 'computer',
        'name': 'Computer Engineering',
        'short': 'Computer',
        'icon': 'fa-laptop-code',
        'hod': 'Dr. Balasaheb S. Tarle',
        'email': None,
        'programmes': ['UG (B.Tech)', 'PG (M.Tech)', 'Ph.D. Research Centre'],
        'nba': True,
        'description': 'Software engineering, algorithms, networking, cybersecurity, database systems, and doctoral research.',
        'url': 'https://kbtcoe.org/computer-department/',
    },
    {
        'slug': 'information-technology',
        'name': 'Information Technology',
        'short': 'IT',
        'icon': 'fa-network-wired',
        'hod': 'Verify on official portal',
        'email': 'hod.it@kbtcoe.org',
        'programmes': ['UG (B.Tech)'],
        'nba': True,
        'description': 'Web engineering, cloud computing, distributed systems, data management, and enterprise applications.',
        'url': 'https://kbtcoe.org/department-of-information-technology/',
    },
    {
        'slug': 'mechanical',
        'name': 'Mechanical Engineering',
        'short': 'Mechanical',
        'icon': 'fa-cogs',
        'hod': 'Dr. Amol B. Kakade',
        'email': 'hod.mech@kbtcoe.org',
        'programmes': ['UG (B.Tech)', 'PG (M.Tech)', 'Ph.D. Research Centre'],
        'nba': True,
        'description': 'Design, thermal engineering, CAD/CAM, manufacturing systems, and industrial innovation.',
        'url': 'https://kbtcoe.org/mechanical-department/',
    },
    {
        'slug': 'entc',
        'name': 'Electronics & Telecommunication Engineering',
        'short': 'E&TC',
        'icon': 'fa-microchip',
        'hod': 'Dr. Bhausaheb N. Rajole',
        'email': 'hod.etc@kbtcoe.org',
        'programmes': ['UG (B.Tech)', 'PG (M.Tech VLSI & Embedded)'],
        'nba': False,
        'description': 'VLSI design, embedded systems, communication networks, signal processing, and IoT.',
        'url': 'https://kbtcoe.org/electronics-and-telecommunication-department/',
    },
    {
        'slug': 'civil',
        'name': 'Civil Engineering',
        'short': 'Civil',
        'icon': 'fa-building',
        'hod': 'Dr. Yuvaraj M. Bhirud',
        'email': 'hod.civil@kbtcoe.org',
        'programmes': ['UG (B.Tech)', 'Ph.D. Research Centre'],
        'nba': True,
        'description': 'Structural engineering, geotechnical analysis, environmental studies, and construction management.',
        'url': 'https://kbtcoe.org/civil-department/',
    },
    {
        'slug': 'electrical',
        'name': 'Electrical Engineering',
        'short': 'Electrical',
        'icon': 'fa-bolt',
        'hod': 'Dr. Yogesh Punjaram Patil',
        'email': 'hod.electrical@kbtcoe.org',
        'programmes': ['UG (B.Tech)'],
        'nba': False,
        'description': 'Power systems, control engineering, electrical machines, and renewable energy systems.',
        'url': 'https://kbtcoe.org/electrical-engineering/',
    },
    {
        'slug': 'instrumentation',
        'name': 'Instrumentation & Control Engineering',
        'short': 'I&C',
        'icon': 'fa-sliders',
        'hod': 'Dr. Bhagsen Jagannath Parvat',
        'email': None,
        'programmes': ['UG (B.Tech)'],
        'nba': True,
        'description': 'Process control, industrial automation, sensors, biomedical instrumentation, and PLC/SCADA.',
        'url': 'https://kbtcoe.org/instrumentation-and-control-department/',
    },
    {
        'slug': 'automation-robotics',
        'name': 'Automation & Robotics',
        'short': 'A&R',
        'icon': 'fa-robot',
        'hod': 'Dr. Amol B. Kakade',
        'email': 'hod.mech@kbtcoe.org',
        'programmes': ['UG (B.Tech)'],
        'nba': False,
        'description': 'Industrial robotics, mechatronics, smart manufacturing, control logic, and autonomous systems.',
        'url': 'https://kbtcoe.org/automation-and-robotics/',
    },
    {
        'slug': 'mba',
        'name': 'Master of Business Administration (MBA)',
        'short': 'MBA',
        'icon': 'fa-briefcase',
        'hod': 'Dr. Deepak T. Khairnar',
        'email': 'hod.mba@kbtcoe.org',
        'programmes': ['PG (MBA)'],
        'nba': False,
        'description': 'Postgraduate management education preparing leaders in finance, marketing, HR, and operations.',
        'url': 'https://kbtcoe.org/masters-of-business-administration-2/',
    },
    {
        'slug': 'applied-sciences',
        'name': 'Applied Sciences & Humanities',
        'short': 'FE / ASH',
        'icon': 'fa-atom',
        'hod': 'Verify on official portal',
        'email': None,
        'programmes': ['First Year Foundation'],
        'nba': False,
        'description': 'Physics, chemistry, mathematics, and professional communication foundations for First Year Engineering.',
        'url': 'https://kbtcoe.org/first-year-engineering/',
    },
]

PROGRAMMES = {
    'ug': [
        'Computer Engineering', 'Mechanical Engineering', 'Information Technology',
        'Electronics & Telecommunication Engineering', 'Civil Engineering',
        'Artificial Intelligence & Data Science', 'Electrical Engineering',
        'Instrumentation & Control Engineering', 'Automation & Robotics',
    ],
    'pg': [
        {'name': 'M.Tech in Computer Engineering', 'url': 'https://kbtcoe.org/computer-department/'},
        {'name': 'M.Tech in E&TC (VLSI & Embedded Systems)', 'url': 'https://kbtcoe.org/electronics-and-telecommunication-department/'},
        {'name': 'M.Tech in Mechanical Engineering', 'url': 'https://kbtcoe.org/mechanical-department/'},
        {'name': 'Master of Business Administration (MBA)', 'url': 'https://kbtcoe.org/first-year-mba-admission/'},
    ],
    'phd': [
        {'name': 'Ph.D. Research Centre — Computer Engineering', 'url': 'https://kbtcoe.org/computer-department/'},
        {'name': 'Ph.D. Research Centre — Civil Engineering', 'url': 'https://kbtcoe.org/civil-department/'},
        {'name': 'Ph.D. Research Centre — Mechanical Engineering', 'url': 'https://kbtcoe.org/mechanical-department/'},
    ],
}

ADMISSIONS = [
    {
        'title': 'First Year B.Tech / B.E.',
        'eligibility': 'HSC (12th Science) with Physics & Mathematics + Chemistry/Bio/Tech Vocational. Min. 45% PCM (40% reserved Maharashtra) and valid MHT-CET or JEE Main score.',
        'url': 'https://kbtcoe.org/first-year-b-tech-admission-2025-26/',
        'status': 'Verify latest 2026-27 schedule',
    },
    {
        'title': 'Direct Second Year Engineering (DSE)',
        'eligibility': 'Diploma in Engineering/Technology (min. 45% / 40% reserved) or B.Sc. with Mathematics through CAP.',
        'url': 'https://kbtcoe.org/dseadmission/',
        'status': 'Verify latest cycle on CET Cell',
    },
    {
        'title': 'First Year M.Tech',
        'eligibility': 'Bachelor’s degree in relevant Engineering branch (min. 50% / 45% reserved) with valid GATE score or sponsored experience.',
        'url': 'https://kbtcoe.org/admission/m-tech/',
        'status': 'Verify latest intake & dates',
    },
    {
        'title': 'First Year MBA',
        'eligibility': 'Recognized 3-year Bachelor’s degree (min. 50% / 45% reserved) with valid MAH-MBA CET / CAT / CMAT / MAT / XAT / GMAT score.',
        'url': 'https://kbtcoe.org/first-year-mba-admission/',
        'status': 'Verify latest fee & dates',
    },
    {
        'title': 'Ph.D. Programme',
        'eligibility': 'As per Savitribai Phule Pune University (SPPU) PET / NET / SET / GATE norms and research centre seat availability.',
        'url': 'https://kbtcoe.org/phd-admission/',
        'status': 'Check SPPU notifications',
    },
]

SCHOLARSHIPS = [
    {'name': 'MahaDBT Social Welfare Scholarships', 'detail': 'For SC, ST, OBC, VJ/DT, NT, and SBC category students as per Maharashtra Govt. norms.'},
    {'name': 'EBC Tuition Fee Concession', 'detail': 'Partial tuition concession for eligible open-category students meeting family income limits.'},
    {'name': 'TFWS (Tuition Fee Waiver Scheme)', 'detail': '100% tuition fee waiver for meritorious economically weaker candidates allotted via CAP.'},
    {'name': 'Minority & Earn-and-Learn Schemes', 'detail': 'Notified minority scholarships and SPPU-backed student support schemes.'},
]

PLACEMENTS = {
    'url': 'https://kbtcoe.org/t-p/placement-statistics/',
    'committee_url': 'https://kbtcoe.org/t-p-committee/',
    'recruiters_url': 'https://kbtcoe.org/t-p/our-recruiters/',
    'tpo_url': 'https://kbtcoe.org/t-p/contact-tpo/',
    'highlights': [
        {'label': 'T&P Training', 'value': 'In-House'},
        {'label': 'Campus Facilities', 'value': 'GD & Interview Halls'},
        {'label': 'Recruiter Sectors', 'value': 'IT, Core, Finance'},
        {'label': 'Reference Note', 'value': 'Verify latest batch stats'},
    ],
    'recruiters': [
        'TCS', 'Infosys', 'Wipro', 'Cognizant', 'Capgemini', 'Persistent Systems',
        'Zensar Technologies', 'Winjit', 'Netwin Infosolutions', 'Bosch',
        'Mahindra & Mahindra', 'L&T', 'Volkswagen', 'Reliance Industries',
        'Armstrong', 'Technoforce', 'HDFC Bank', 'Neeyamo',
    ],
}

FACILITIES = [
    {'title': 'Central Library', 'icon': 'fa-book-open', 'desc': 'Textbooks, reference volumes, national/international journals, digital resources, and OPAC search.', 'url': 'https://kbtcoe.org/library/'},
    {'title': "Boys' Hostel", 'icon': 'fa-building', 'desc': 'G+13 floor residence (~576 capacity, 4 per room) with lifts, dining/mess, gym, medical room, TV lounge, and fire safety.', 'url': 'https://kbtcoe.org/facilities/boys-hostel/'},
    {'title': "Girls' Hostel", 'icon': 'fa-house-user', 'desc': 'Walking-distance campus hostel with furnished rooms, hygienic mess, reading room, TV room, 24/7 security, and CCTV.', 'url': 'https://kbtcoe.org/hostel/'},
    {'title': 'Internet & Campus Wi-Fi', 'icon': 'fa-wifi', 'desc': '1.5 Gbps BSNL leased line, 300 Mbps broadband backup, 5.8 GHz RF link covering academic blocks, library, and hostels.', 'url': 'https://kbtcoe.org/internet-facility/'},
    {'title': 'Transport Facility', 'icon': 'fa-bus', 'desc': 'College bus network connecting major areas across Nashik city for convenient student commuting.', 'url': 'https://kbtcoe.org/facilities/transport-facility/'},
    {'title': 'Sports & Gymkhana', 'icon': 'fa-dumbbell', 'desc': 'Indoor badminton, gym, treadmills, table tennis, chess, carrom, plus cricket, football, basketball, volleyball, and tennis.', 'url': 'https://kbtcoe.org/gymkhana/'},
    {'title': 'Counselling & ERP', 'icon': 'fa-hands-helping', 'desc': 'Student counselling services, MVP ERP portal, Moodle LMS, Virtual Labs, and canteen facilities.', 'url': 'https://kbtcoe.org/facilities/counselling/'},
    {'title': 'SAP Training Center', 'icon': 'fa-certificate', 'desc': 'Specialized KBTCOE SAP training facility supporting industry-aligned certifications and skill development.', 'url': 'https://kbtcoe.org/sap-center/'},
]

ACTIVITIES = [
    {'title': 'Technical Chapters', 'items': ['ISTE Student Chapter', 'IEEE Student Branch', 'ACM Student Chapter', 'SAE India (SUPRA, TIFAN, GOKART)']},
    {'title': 'Student Clubs', 'items': ['Astronomy Club', 'Techno Club', 'Cyber Club', 'Literature Club', 'Cultural Club', 'Sports Club', 'Nature & Social Activity Club', 'Refrigeration Club']},
    {'title': 'Innovation & Research', 'items': ['ED & Startup Cell', 'Innovation Cell & NISP', 'Avishkar Research Competition', 'Patents, Design & Copyrights']},
    {'title': 'Community Outreach', 'items': ['National Service Scheme (NSS)', 'Green Campus Initiatives', 'Student Achievements & Events']},
]
