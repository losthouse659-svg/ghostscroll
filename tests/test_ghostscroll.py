from fastapi.testclient import TestClient
from app import app, GhostScrollState


def test_budget_blur_and_rep_unlock():
    st = GhostScrollState(daily_budget_minutes=10, reps_required=3, unlock_minutes_reward=15)
    assert st.is_blurred is False
    st.add_usage(10)
    assert st.is_blurred is True
    for _ in range(2):
        res = st.record_rep(1)
        assert res["just_unlocked"] is False
    res = st.record_rep(1)
    assert res["just_unlocked"] is True
    assert st.is_blurred is False
    assert st.remaining_minutes == 15.0


def test_ghostscroll_api():
    client = TestClient(app)
    assert client.get("/api/status").status_code == 200
    assert client.post("/api/usage", json={"minutes": 5}).status_code == 200
    assert client.post("/api/rep").status_code == 200
