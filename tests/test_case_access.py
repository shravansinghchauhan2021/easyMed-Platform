"""A patient's case may be seen only by its rural doctor, its specialist and the patient."""
import io

import pytest

from conftest import query

ON_THE_CASE = ['rural', 'neuro', 'patient']
OUTSIDERS = ['other_rural', 'other_neuro', 'cardio', 'other_patient']
SECRET = 'private-note-7391'


@pytest.fixture
def scan(people, case):
    reply = people['rural'].browser.post(f'/upload_imaging/{case}', data={
        'imaging_file': (io.BytesIO(b'scan bytes'), 'scan.png')}).get_json()
    assert reply['success']
    return reply['file_path']


@pytest.fixture
def chat_message(people, case):
    people['rural'].live_chat().emit('send_message', {'patient_id': case, 'message': SECRET})
    assert query('SELECT message FROM messages')[0]['message'] == SECRET


@pytest.mark.parametrize('name', ON_THE_CASE)
def test_people_on_the_case_can_open_its_files(people, case, scan, name):
    browser = people[name].browser
    assert browser.get(f'/api/patient_images/{case}').get_json()['images'][0]['file_path'] == scan
    assert browser.get(f'/medical_file/{scan}').data == b'scan bytes'


@pytest.mark.parametrize('name', OUTSIDERS)
def test_outsiders_cannot_open_its_files(people, case, scan, name):
    browser = people[name].browser
    assert browser.get(f'/api/patient_images/{case}').status_code == 403
    for page in (f'/medical_file/{scan}', f'/uploads/{scan}', f'/imaging_viewer/{case}', f'/generate_report/{case}'):
        assert browser.get(page).status_code == 404


@pytest.mark.parametrize('name', ON_THE_CASE)
def test_people_on_the_case_can_read_the_chat(people, case, chat_message, name):
    assert SECRET.encode() in people[name].browser.get(f'/chat/{case}').data


@pytest.mark.parametrize('name', OUTSIDERS)
def test_outsiders_cannot_read_the_chat(people, case, chat_message, name):
    reply = people[name].browser.get(f'/chat/{case}')
    assert SECRET.encode() not in reply.data


def test_only_the_patient_can_open_the_patient_case_page(people, case):
    assert people['patient'].browser.get(f'/patient_case/{case}').status_code == 200
    assert people['other_patient'].browser.get(f'/patient_case/{case}').status_code == 302


@pytest.mark.parametrize('name', OUTSIDERS)
def test_outsiders_cannot_send_or_receive_live_messages(people, case, name):
    outsider, doctor = people[name].live_chat(), people['rural'].live_chat()
    outsider.emit('join_room', {'patient_id': case})
    outsider.emit('send_message', {'patient_id': case, 'message': 'let me in'})
    assert query('SELECT id FROM messages') == []

    doctor.emit('join_room', {'patient_id': case})
    doctor.emit('send_message', {'patient_id': case, 'message': SECRET})
    assert 'receive_message' in [event['name'] for event in doctor.get_received()]
    assert 'receive_message' not in [event['name'] for event in outsider.get_received()]


@pytest.mark.parametrize('name', OUTSIDERS + ['patient'])
def test_case_can_be_deleted_only_by_its_doctors(people, case, name):
    people[name].browser.post(f'/delete_patient/{case}')
    assert len(query('SELECT id FROM patients')) == 1


@pytest.mark.parametrize('name', OUTSIDERS + ['patient', 'rural'])
def test_only_the_assigned_specialist_can_accept_or_complete(people, case, name):
    browser = people[name].browser
    for action in ('accept_case', 'complete_case'):
        assert browser.post(f'/{action}/{case}').get_json()['success'] is False
    browser.post(f'/update_case_status/{case}', data={'action': 'accept'})
    assert query('SELECT status FROM patients')[0]['status'] == 'Pending'


def test_a_chat_attachment_can_be_opened_by_people_on_the_case(people, case):
    rural = people['rural']
    name = rural.browser.post(f'/upload_chat_attachment/{case}', data={
        'file': (io.BytesIO(b'report bytes'), 'report.pdf')}).get_json()['filename']
    rural.live_chat().emit('send_message', {'patient_id': case, 'file_path': name})
    assert people['neuro'].browser.get(f'/uploads/{name}').data == b'report bytes'
    assert people['other_patient'].browser.get(f'/uploads/{name}').status_code == 404


def test_a_file_from_another_case_cannot_be_opened_by_attaching_its_name(people, case, scan):
    """The other rural doctor names someone else's scan in a message on their own case."""
    other = people['other_rural']
    other.browser.post('/add_patient', data={'patient_name': 'Own Patient', 'specialist_type': 'Neurologist'})
    own_case = query('SELECT id FROM patients WHERE rural_doctor_id = ?', (other.id,))[0]['id']
    other.live_chat().emit('send_message', {'patient_id': own_case, 'message': 'x', 'file_path': scan})
    assert other.browser.get(f'/medical_file/{scan}').status_code == 404
