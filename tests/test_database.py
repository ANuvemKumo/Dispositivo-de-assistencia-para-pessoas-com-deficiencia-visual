from backend.database.database import initialize, save_analysis, history


def test_analysis_round_trip(tmp_path):
    database = tmp_path / "test.db"
    initialize(database)
    result = {"timestamp": "2026-01-01T00:00:00+00:00", "people_detected": 1,
              "faces_detected": 1, "text_detected": ["SAÍDA"], "colors": ["azul"],
              "message": "Pessoa detectada", "processing_ms": 3.4}
    save_analysis(result, "in.jpg", "out.jpg", path=database)
    assert history(1, path=database)[0]["detected_text"] == ["SAÍDA"]
