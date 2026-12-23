import pytest

from conftest import PASSWORD, query


@pytest.mark.parametrize('name, page', [
    ('rural', '/rural_dashboard'), ('neuro', '/specialist_dashboard'), ('patient', '/patient_dashboard')])
def test_each_role_lands_on_its_own_dashboard(people, anonymous, name, page):
    reply = anonymous.post('/login', data={'username': name, 'password': PASSWORD})
    assert reply.status_code == 302 and reply.location == page
    assert anonymous.get(page).status_code == 200


def test_wrong_password_is_refused(people, anonymous):
    reply = anonymous.post('/login', data={'username': 'rural', 'password': 'wrong'})
    assert b'Invalid username or password' in reply.data
    assert anonymous.get('/rural_dashboard').status_code == 302


def test_login_is_blocked_after_five_wrong_passwords(people, anonymous):
    for _ in range(5):
        anonymous.post('/login', data={'username': 'rural', 'password': 'wrong'})
    reply = anonymous.post('/login', data={'username': 'rural', 'password': PASSWORD})
    assert b'Too many failed attempts' in reply.data


def test_logout_ends_the_session(people):
    browser = people['rural'].browser
    assert browser.get('/rural_dashboard').status_code == 200
    browser.get('/logout')
    assert browser.get('/rural_dashboard').status_code == 302


@pytest.mark.parametrize('page', [
    '/rural_dashboard', '/specialist_dashboard', '/patient_dashboard', '/my_patients', '/pending_requests',
    '/active_chats', '/case_history', '/profile', '/chat/1', '/patient_case/1', '/imaging_viewer/1',
    '/uploads/report.pdf', '/medical_file/scan.png', '/generate_report/1'])
def test_private_pages_need_login(anonymous, page):
    reply = anonymous.get(page)
    assert reply.status_code == 302 and '/login' in reply.location


def test_passwords_are_not_stored_as_plain_text(people):
    assert all(PASSWORD not in row['password'] for row in query('SELECT password FROM users'))
