from fastapi.testclient import TestClient
from analyst.api.main import app
from analyst.api import routes
from analyst.core.config import settings

def test_dashboard_and_mocked_analysis(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "upload_dir", tmp_path)
    monkeypatch.setattr(settings, "groq_api_key", "test-only")
    with TestClient(app) as client:
        assert client.get("/").status_code == 200
        response = client.post("/upload", files={"file": ("data.csv", b"region,revenue,date\nnorth,10,2026-01-01\nsouth,20,bad\n", "text/csv")})
        assert response.status_code == 200
        path = "/datasets/" + response.json()["data_uid"] + "/analysis"
        monkeypatch.setattr(routes, "plan", lambda *args: {"function":"group_by","arguments":{"group_column":"region","value_column":"revenue","how":"sum"}})
        assert client.post(path,json={"question":"Totals"}).json()["result"] == {"north":10,"south":20}
        monkeypatch.setattr(routes, "plan", lambda *args: {"function":"time_trend","arguments":{"date_column":"date","value_column":"revenue","how":"sum","freq":"M"}})
        assert client.post(path,json={"question":"Trend"}).json()["result"]["dropped_rows"] == 1
        monkeypatch.setattr(routes, "plan", lambda *args: {"function":"unknown","arguments":{}})
        assert client.post(path,json={"question":"Unknown"}).status_code == 422
