import pytest

from conftest import easymed, execute, query

MOBILE = '9123456780'


def ask_for_code(browser):
    return browser.post('/api/send_registration_otp', json={'mobile': MOBILE}).get_json()


def register(browser, otp, **changes):
    form = {'username': 'newdoctor', 'profession': 'Rural Doctor', 'mobile': MOBILE,
            'password': 'long-enough-1', 'otp': otp, **changes}
    return browser.post('/register', data=form)


def registered():
    return len(query("SELECT id FROM users WHERE username = 'newdoctor'")) == 1


def wrong(code):
    return '100000' if code != '100000' else '100001'


def test_register_with_the_right_code_then_log_in(anonymous, sms):
    assert ask_for_code(anonymous)['success']
    register(anonymous, sms[-1])
    assert registered()
    reply = anonymous.post('/login', data={'username': 'newdoctor', 'password': 'long-enough-1'})
    assert reply.location == '/rural_dashboard'


def test_wrong_code_is_refused(anonymous, sms):
    ask_for_code(anonymous)
    register(anonymous, wrong(sms[-1]))
    assert not registered()


def test_expired_code_is_refused(anonymous, sms):
    ask_for_code(anonymous)
    execute('UPDATE otp_codes SET expires_at = 1')
    register(anonymous, sms[-1])
    assert not registered()


def test_code_stops_working_after_five_wrong_tries(anonymous, sms):
    ask_for_code(anonymous)
    for _ in range(5):
        register(anonymous, wrong(sms[-1]))
    register(anonymous, sms[-1])
    assert not registered()


def test_code_works_only_once(sms):
    code, _ = easymed.issue_otp(MOBILE, 'registration')
    assert easymed.verify_otp(MOBILE, 'registration', code)
    assert not easymed.verify_otp(MOBILE, 'registration', code)


def test_registration_code_cannot_reset_a_password():
    code, _ = easymed.issue_otp(MOBILE, 'registration')
    assert not easymed.verify_otp(MOBILE, 'forgot', code)


def test_code_is_stored_only_as_a_hash(anonymous, sms):
    ask_for_code(anonymous)
    row = query('SELECT * FROM otp_codes')[0]
    assert sms[-1] not in row['code_hash'] and len(row['code_hash']) == 64


def test_second_code_needs_a_30_second_wait(anonymous, sms):
    assert ask_for_code(anonymous)['success']
    assert not ask_for_code(anonymous)['success']
    assert len(sms) == 1


@pytest.mark.parametrize('changes', [{'password': 'short'}, {'profession': 'Administrator'}])
def test_bad_registration_details_are_refused(anonymous, sms, changes):
    ask_for_code(anonymous)
    register(anonymous, sms[-1], **changes)
    assert not registered()


def test_forgotten_password_can_be_reset(people, anonymous, sms):
    mobile = '9000000010'       # the rural doctor
    anonymous.post('/api/send_forgot_otp', json={'mobile': mobile})
    assert anonymous.post('/forgot_password', data={'mobile': mobile, 'otp': sms[-1]}).location == '/reset_password'
    anonymous.post('/reset_password', data={'password': 'brand-new-1', 'confirm_password': 'brand-new-1'})
    reply = anonymous.post('/login', data={'username': 'rural', 'password': 'brand-new-1'})
    assert reply.location == '/rural_dashboard'


def test_password_reset_page_needs_a_verified_code(anonymous):
    assert anonymous.get('/reset_password').location == '/forgot_password'


def test_forgot_password_does_not_reveal_who_is_registered(people, anonymous, sms):
    known = anonymous.post('/api/send_forgot_otp', json={'mobile': '9000000010'}).get_json()
    unknown = anonymous.post('/api/send_forgot_otp', json={'mobile': '9999999999'}).get_json()
    assert known == unknown and len(sms) == 1
