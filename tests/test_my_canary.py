"""B1 — test tự viết cho StickyRouter (canary giữ nguyên bundle theo session)."""

from lab.canary import StickyRouter


def _sessions(n=1000):
    return [f"ticket-{i}" for i in range(n)]


def test_ramp_up_never_changes_existing_sessions():
    """Tăng 5% -> 25% -> 50%: session đã mở giữ nguyên cohort. Bốc thăm lại mỗi lượt sẽ làm test này fail,
    vì session stable có bucket 5..49 sẽ bị đổi sang canary khi tỉ lệ tăng."""
    r = StickyRouter()
    r.set_percent(5)
    first = {s: r.assign(s) for s in _sessions()}
    assert any(c == "stable" and 5 <= r.bucket(s) < 50 for s, c in first.items())  # có session sẽ bị đổi nếu bốc lại
    for pct in (25, 50):
        r.set_percent(pct)
        for s, cohort in first.items():
            assert r.assign(s) == cohort


def test_new_sessions_follow_current_percent():
    r = StickyRouter()
    r.set_percent(25)
    for s in _sessions():
        expected = "canary" if r.bucket(s) < 25 else "stable"
        assert r.assign(s) == expected


def test_ramp_down_also_sticky():
    """Giảm tỉ lệ (50% -> 0%) cũng không được kéo session canary đang mở về stable giữa chừng."""
    r = StickyRouter()
    r.set_percent(50)
    canary = [s for s in _sessions(200) if r.assign(s) == "canary"]
    assert canary
    r.set_percent(0)
    assert all(r.assign(s) == "canary" for s in canary)


def test_abort_drains_canary_and_routes_new_sessions_to_stable():
    r = StickyRouter()
    r.set_percent(50)
    old = {s: r.assign(s) for s in _sessions(200)}
    expected_drain = sorted(s for s, c in old.items() if c == "canary")

    drained = r.abort()
    assert drained == expected_drain
    assert r.canary_percent == 0
    # Session cũ giữ cohort để drain có kiểm soát; session mới luôn đi stable.
    assert all(r.assign(s) == c for s, c in old.items())
    assert all(r.assign(f"new-{i}") == "stable" for i in range(200))


def test_end_session_releases_assignment():
    r = StickyRouter()
    r.set_percent(100)
    assert r.assign("t-1") == "canary"
    r.end_session("t-1")
    r.set_percent(0)
    assert r.assign("t-1") == "stable"  # ticket mới cùng id được gán lại theo tỉ lệ hiện tại
