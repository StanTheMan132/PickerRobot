from picker.vision import ScanResult, StubVisionClient


def test_poll_none_until_delay(clock):
    v = StubVisionClient(clock, delay_s=0.5)
    v.request_scan(0, "M8_nut")
    clock.now = 0.4
    assert v.poll() is None
    clock.now = 0.5
    assert isinstance(v.poll(), ScanResult)


def test_returns_result_once_with_matching_request_id(clock):
    v = StubVisionClient(clock, delay_s=0.0)
    rid = v.request_scan(0, "M8_nut")
    r = v.poll()
    assert r.request_id == rid and r.status == "OK"
    assert v.poll() is None


def test_request_ids_increment(clock):
    v = StubVisionClient(clock)
    assert [v.request_scan(0, "a"), v.request_scan(0, "a")] == [1, 2]


def test_count_status_and_request_id_overrides(clock):
    v = StubVisionClient(clock, delay_s=0.0)
    v.next_count = 5
    v.next_status = "PARTIAL"
    v.force_request_id = 99
    v.request_scan(0, "M8_nut")
    r = v.poll()
    assert (r.counts, r.status, r.request_id) == ({"M8_nut": 5}, "PARTIAL", 99)
    assert len([o for o in r.objects if o.type == "M8_nut"]) == 5


def test_no_result_without_request(clock):
    assert StubVisionClient(clock).poll() is None
