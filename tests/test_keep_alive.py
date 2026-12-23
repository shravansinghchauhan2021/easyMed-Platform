from datetime import datetime

import pytest

from conftest import easymed


@pytest.mark.parametrize('hour, minute, paused', [
    (0, 59, False), (1, 0, True), (6, 59, True), (7, 0, False), (15, 0, False)])
def test_night_pause_is_1_am_to_7_am_in_india(hour, minute, paused):
    assert easymed.is_night_pause(datetime(2027, 1, 5, hour, minute, tzinfo=easymed.INDIA_TIME)) is paused


@pytest.mark.parametrize('night, pings', [(True, 0), (False, 2)])
def test_pings_are_sent_only_outside_the_pause(monkeypatch, night, pings):
    class Stop(BaseException):
        pass

    waits, sent = [], []

    def fake_sleep(seconds):
        waits.append(seconds)
        if len(waits) == 4:         # start-up wait and two full rounds are done
            raise Stop

    monkeypatch.setattr(easymed, 'is_night_pause', lambda: night)
    monkeypatch.setattr(easymed.time, 'sleep', fake_sleep)
    monkeypatch.setattr(easymed.requests, 'get', lambda url, timeout: sent.append(url))
    with pytest.raises(Stop):
        easymed.keep_alive('https://example.test')
    assert sent == ['https://example.test/ping'] * pings
