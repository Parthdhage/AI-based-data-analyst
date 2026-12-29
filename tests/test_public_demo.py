from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_public_demo_profile_sample():
    r = client.post("/demo/profile")
    assert r.status_code == 200
    assert r.json()["rows"] == 6
    assert "revenue" in r.json()["numeric_columns"]

def test_public_demo_uses_original_aggregations():
    r = client.post("/demo/analyze", data={"category": "region", "value_column": "revenue"})
    assert r.status_code == 200
    assert r.json()["result"]["West"] == 2750

def test_upload_is_stateless_and_bounded():
    r = client.post("/demo/profile", files={"file": ("a.csv", b"x,y\na,2\n")})
    assert r.json()["rows"] == 1
    assert client.post("/demo/profile").json()["rows"] == 6
    assert client.post("/demo/profile", files={"file": ("a.csv", b"x" * (512 * 1024 + 1))}).status_code == 413
    assert client.post("/demo/profile", files={"file": ("a.txt", b"x,y\na,2")}).status_code == 400

def test_local_storage_routes_not_public():
    assert client.post("/upload").status_code == 404
    assert client.get("/").status_code == 200
    assert client.post("/demo/analyze", data={"category":"region","value_column":"region"}).status_code == 422


def test_data_quality_and_sample_download():
    r = client.post("/demo/profile", files={"file": ("quality.csv", b"category,value\na,2\na,2\nb,\n")})
    assert r.status_code == 200
    assert r.json()["missing_cells"] == 1
    assert r.json()["duplicate_rows"] == 1
    assert "value" in r.json()["types"]
    s = client.get("/demo/sample.csv")
    assert s.status_code == 200
    assert b"date,region,revenue,orders" in s.content


def test_groq_is_optional_and_plan_is_bounded(monkeypatch):
    import app as module
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("DATALENS_AI_ACCESS_CODE", raising=False)
    assert client.get("/demo/ai-status").json() == {"available": False}
    assert client.post("/demo/ask", data={"question": "Revenue by region", "access_code": "test"}).status_code == 503
    monkeypatch.setenv("GROQ_API_KEY", "test-only")
    monkeypatch.setenv("DATALENS_AI_ACCESS_CODE", "test-code")
    assert client.get("/demo/ai-status").json() == {"available": True}
    assert client.post("/demo/ask", data={"question": "Revenue by region", "access_code": "wrong"}).status_code == 403
    def fake_plan(question, schema):
        assert "rows" in schema and "numeric_columns" in schema
        assert set(schema) == {"rows", "columns", "numeric_columns"}
        return "group_by", {"group_column": "region", "value_column": "revenue", "how": "sum"}
    monkeypatch.setattr(module, "groq_plan", fake_plan)
    r = client.post("/demo/ask", data={"question": "Revenue by region", "access_code": "test-code"})
    assert r.status_code == 200
    assert r.json()["result"]["West"] == 2750
    assert r.json()["plan"]["operation"] == "group_by"
    monkeypatch.setattr(module, "groq_plan", lambda *args: ("top_n", {"group_column": "region", "value_column": "revenue", "how": "sum", "n": 10000, "direction": "top"}))
    assert client.post("/demo/ask", data={"question": "Rank", "access_code": "test-code"}).status_code == 422
