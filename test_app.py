from datetime import datetime
import app

def test_status_and_staleness():
    now = datetime(2026, 12, 23, 12, 0, tzinfo=app.SGT)
    feed = {"items": [{"carpark_data": [{"carpark_number": "X", "update_datetime": "2026-12-23T11:59:00",
        "carpark_info": [{"lot_type": "C", "total_lots": "250", "lots_available": "68"}]}]}]}
    app.live.update(data=app.parse_availability(feed), ok=True)
    v = app.view({"id": "X"}, now)
    assert (v["occupied"], v["occupancy"], v["status"], v["data"]) == (182, 72.8, "available", "LIVE")
    old = app.view({"id": "X"}, now.replace(hour=13))
    assert (old["status"], old["data"]) == ("unknown", "CACHED")
    assert app.view({"id": "Y"}, now)["available"] is None

def test_svy21():
    lng, lat = app.to_wgs.transform(30314.7936, 31490.4942)  # Albert Centre
    assert 1.29 < lat < 1.31 and 103.84 < lng < 103.87
