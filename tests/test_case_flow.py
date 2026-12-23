"""The main job of easyMed: a case goes from the rural doctor to the specialist and back."""
import io

import pytest

from conftest import add_case, easymed, query


def test_case_from_start_to_finished_report(people, case):
    rural, neuro, patient = (people[n] for n in ('rural', 'neuro', 'patient'))

    def status():
        return query('SELECT status FROM patients WHERE id = ?', (case,))[0]['status']

    assert status() == 'Pending'
    assert neuro.browser.post(f'/accept_case/{case}').get_json()['success']
    assert status() == 'Accepted'

    neuro.live_chat().emit('send_message', {'patient_id': case, 'message': 'How long has it lasted?'})
    assert status() == 'In Consultation'

    reply = neuro.browser.post(f'/complete_case/{case}', data={'final_diagnosis': 'Migraine', 'recommendations': 'Rest'})
    assert reply.get_json()['success']
    assert status() == 'Completed'
    for person in (rural, neuro, patient):
        assert person.browser.get(f'/generate_report/{case}').data.startswith(b'%PDF')


def test_case_is_linked_to_the_patient_account_by_mobile_number(people):
    case = add_case(people, patient_mobile='+91 90000-00012')
    assert query('SELECT patient_user_id FROM patients WHERE id = ?', (case,))[0]['patient_user_id'] == people['patient'].id


def test_assigned_specialist_is_notified(people, case):
    notes = query('SELECT message FROM notifications WHERE user_id = ?', (people['neuro'].id,))
    assert len(notes) == 1 and 'Test Patient' in notes[0]['message']


def test_notifications_can_be_marked_as_read(people, case):
    neuro = people['neuro']
    assert neuro.browser.post('/mark_notifications_read').get_json()['success']
    assert query('SELECT read_status FROM notifications WHERE user_id = ?', (neuro.id,))[0]['read_status']


@pytest.mark.parametrize('signs', [
    {'problem_description': 'sudden stroke symptoms'}, {'oxygen_level': '85'}, {'heart_rate': '130'},
    {'consciousness_level': 'Unconscious'}])
def test_danger_signs_make_a_case_an_emergency(people, signs):
    case = add_case(people, **signs)
    assert query('SELECT priority FROM patients WHERE id = ?', (case,))[0]['priority'] == 'Emergency'


def test_ordinary_case_is_not_an_emergency(people, case):
    assert query('SELECT priority FROM patients')[0]['priority'] == 'Normal'


@pytest.mark.parametrize('words, specialist', [
    ('chest pain', 'Cardiologist'), ('seizure', 'Neurologist'), ('itching rash', 'Dermatologist'),
    ('kidney trouble', 'Nephrologist'), ('asthma', 'Pulmonologist'), ('a new lump', 'Oncologist')])
def test_specialist_suggestion(words, specialist):
    assert easymed.suggest_specialist_ai(words) == specialist


def test_dangerous_file_types_are_refused(people, case):
    reply = people['rural'].browser.post(f'/upload_imaging/{case}', data={
        'imaging_file': (io.BytesIO(b'x'), 'virus.exe')})
    assert reply.status_code == 400
    assert query('SELECT id FROM medical_images') == []


def test_simulated_scan_analysis_stays_switched_off(people, case):
    assert people['neuro'].browser.post(f'/api/analyze_scan/{case}').status_code == 501
