"""Shared set-up for the easyMed tests.

Safety: the tests never use the live database, Cloudinary, SMS or AI services. Every secret is removed
from the environment before app.py is imported, and all files go to a temporary folder.
By default a temporary SQLite database is used. Set TEST_DATABASE_URL to an EMPTY PostgreSQL database
to run the same tests on PostgreSQL (its tables are cleared before every test).
"""
import os
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for name in ('DATABASE_URL', 'CLOUDINARY_URL', 'GEMINI_API_KEY', 'OPENAI_API_KEY', 'GOOGLE_API_KEY', 'SERPAPI_KEY',
             'FAST2SMS_API_KEY', 'RENDER', 'FORCE_SECURE_COOKIES', 'ENABLE_DEMO_ACCOUNTS',
             'ALLOW_SQLITE_FALLBACK', 'ALLOW_OTP_CONSOLE_FALLBACK', 'ALLOWED_ORIGINS'):
    os.environ.pop(name, None)
os.environ['SECRET_KEY'] = 'only-for-tests'
if os.environ.get('TEST_DATABASE_URL'):
    os.environ['DATABASE_URL'] = os.environ['TEST_DATABASE_URL']

# app.py opens database.db and uploads/ relative to the current folder, so move to a temporary one first
_tmp = tempfile.TemporaryDirectory(prefix='easymed-tests-', ignore_cleanup_errors=True)
os.chdir(_tmp.name)
sys.path.insert(0, str(ROOT))

import app as easymed  # noqa: E402

UPLOADS = os.path.join(_tmp.name, 'uploads')
easymed.app.config.update(TESTING=True, UPLOAD_FOLDER=UPLOADS, IMAGING_FOLDER=os.path.join(UPLOADS, 'imaging'))

PASSWORD = 'correct-horse-1'
PASSWORD_HASH = easymed.generate_password_hash(PASSWORD, method='pbkdf2:sha256:1')   # quick to check, tests only


def pytest_unconfigure():
    os.chdir(ROOT)      # leave the temporary folder so it can be deleted


def query(sql, args=()):
    conn = easymed.get_db_connection()
    try:
        return [dict(r) for r in easymed.db_execute(conn, sql, args).fetchall()]
    finally:
        conn.close()


def execute(sql, args=()):
    conn = easymed.get_db_connection()
    try:
        easymed.db_execute(conn, sql, args)
        conn.commit()
    finally:
        conn.close()


@pytest.fixture(autouse=True)
def clean_start(monkeypatch):
    """Empty tables before each test, and no internet access."""
    for table in ('messages', 'notifications', 'medical_images', 'otp_codes', 'patients', 'users'):
        execute(f'DELETE FROM {table}')
    easymed._LOGIN_FAILS.clear()

    def no_internet(*args, **kwargs):
        raise RuntimeError('tests must not use the internet')
    monkeypatch.setattr('requests.sessions.Session.request', no_internet)


@pytest.fixture
def sms(monkeypatch):
    """Catches OTP messages instead of sending them. sms[-1] is the latest code."""
    codes = []
    monkeypatch.setattr(easymed, 'deliver_otp', lambda mobile, code, label: codes.append(code) or True)
    return codes


@pytest.fixture
def anonymous():
    return easymed.app.test_client()


class Person:
    """A registered user with their own logged-in browser."""

    def __init__(self, username, profession, mobile):
        execute('INSERT INTO users (username, password, profession, mobile_number) VALUES (?, ?, ?, ?)',
                (username, PASSWORD_HASH, profession, mobile))
        self.id = query('SELECT id FROM users WHERE username = ?', (username,))[0]['id']
        self.username = username
        self.browser = easymed.app.test_client()
        reply = self.browser.post('/login', data={'username': username, 'password': PASSWORD})
        assert reply.status_code == 302, 'test user could not log in'

    def live_chat(self):
        return easymed.socketio.test_client(easymed.app, flask_test_client=self.browser)


@pytest.fixture
def people():
    """Three people on the case, and four who have nothing to do with it."""
    roles = {
        'rural': 'Rural Doctor', 'neuro': 'Neurologist', 'patient': 'Patient',
        'other_rural': 'Rural Doctor', 'other_neuro': 'Neurologist', 'cardio': 'Cardiologist',
        'other_patient': 'Patient',
    }
    return {name: Person(name, role, f'90000000{i:02d}') for i, (name, role) in enumerate(roles.items(), 10)}


def add_case(people, specialist='neuro', **changes):
    """The rural doctor adds a case through the real form. Returns the case id."""
    form = {'patient_name': 'Test Patient', 'patient_mobile': '9000000012', 'age': '40',
            'specialist_type': 'Neurologist', 'problem_description': 'mild headache',
            'assigned_specialist_id': str(people[specialist].id), **changes}
    people['rural'].browser.post('/add_patient', data=form)
    return query('SELECT MAX(id) AS id FROM patients')[0]['id']


@pytest.fixture
def case(people):
    return add_case(people)
