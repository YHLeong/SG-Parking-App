import asyncio, math, os, time
from datetime import datetime, timedelta, timezone
import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from pyproj import Transformer

load_dotenv()
SGT = timezone(timedelta(hours=8))
AVAIL_URL = "https://api.data.gov.sg/v1/transport/carpark-availability"
INFO_URL = "https://data.gov.sg/api/action/datastore_search"
INFO_ID = "d_23f946fa557947f93a8043bbef41dd09"
ONEMAP = "https://www.onemap.gov.sg/api"
TTL, STALE_AFTER = 60, timedelta(minutes=30)
to_wgs = Transformer.from_crs(3414, 4326, always_xy=True)  # SVY21 -> WGS84
app = FastAPI()
static = {}
live = {"data": {}, "at": 0.0, "tried": 0.0, "ok": False}
token = {"value": None, "exp": 0.0}
locks = {"static": asyncio.Lock(), "live": asyncio.Lock()}

async def get_json(url, **kw):
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get(url, **kw)
        r.raise_for_status()
        return r.json()

def dg_headers():
    key = os.getenv("DATAGOV_API_KEY")
    return {"x-api-key": key} if key else {}

async def load_static():
    async with locks["static"]:
        if static:
            return
        try:
            j = await get_json(INFO_URL, headers=dg_headers(),
                               params={"resource_id": INFO_ID, "limit": 5000})
            rows = {}
            for r in j["result"]["records"]:
                lng, lat = to_wgs.transform(float(r["x_coord"]), float(r["y_coord"]))
                rows[r["car_park_no"]] = dict(id=r["car_park_no"], address=r["address"],
                    type=r["car_park_type"], lat=lat, lng=lng)
            static.update(rows)
        except (httpx.HTTPError, KeyError, ValueError):
            raise HTTPException(502, "HDB carpark locations are unavailable. Try again shortly.")

def parse_availability(j):
    out = {}
    for c in j["items"][0]["carpark_data"]:
        for i in c["carpark_info"]:
            if i["lot_type"] != "C":
                continue
            try:
                out[c["carpark_number"]] = (int(i["total_lots"]), int(i["lots_available"]),
                    datetime.fromisoformat(c["update_datetime"]).replace(tzinfo=SGT))
            except ValueError:
                pass
    return out

async def refresh_live():
    async with locks["live"]:  # one upstream call for concurrent users
        if time.time() - live["tried"] < TTL:
            return
        live["tried"] = time.time()
        try:
            data = parse_availability(await get_json(AVAIL_URL, headers=dg_headers()))
            live.update(data=data, at=time.time(), ok=True)
        except (httpx.HTTPError, KeyError, IndexError, ValueError):
            live["ok"] = False  # keep the last snapshot, label it CACHED

def view(c, now=None):
    now = now or datetime.now(SGT)
    out = dict(c, total=None, available=None, occupied=None, occupancy=None,
               updated=None, status="unknown", data="UNAVAILABLE")
    rec = live["data"].get(c["id"])
    if not rec:
        return out
    total, free, updated = rec
    if total <= 0 or not 0 <= free <= total:
        return out
    stale = now - updated > STALE_AFTER
    out.update(total=total, available=free, occupied=total - free,
               occupancy=round((total - free) / total * 100, 1), updated=updated.isoformat(),
               data="LIVE" if live["ok"] and not stale else "CACHED")
    if not stale:  # stale counts never colour a marker green
        out["status"] = "full" if free == 0 else "limited" if free <= max(5, total * .1) else "available"
    return out

def metres(a, b, c, d):
    p, q = math.radians(a), math.radians(c)
    h = math.sin((q - p) / 2) ** 2 + math.cos(p) * math.cos(q) * math.sin(math.radians(d - b) / 2) ** 2
    return 12742000 * math.asin(math.sqrt(h))

@app.get("/api/carparks")
async def in_view(south: float, west: float, north: float, east: float):
    await load_static()
    await refresh_live()
    return [view(c) for c in static.values()
            if south <= c["lat"] <= north and west <= c["lng"] <= east]

@app.get("/api/carparks/nearby")
async def nearby(lat: float, lng: float, radius: int = Query(1000, ge=100, le=5000)):
    await load_static()
    await refresh_live()
    hits = [(metres(lat, lng, c["lat"], c["lng"]), c) for c in static.values()]
    return [dict(view(c), distance=round(d)) for d, c in sorted(hits, key=lambda h: h[0]) if d <= radius]

async def onemap_token():
    if os.getenv("ONEMAP_TOKEN"):
        return os.environ["ONEMAP_TOKEN"]
    if token["value"] and time.time() < token["exp"]:
        return token["value"]
    email, password = os.getenv("ONEMAP_EMAIL"), os.getenv("ONEMAP_PASSWORD")
    if not (email and password):
        raise HTTPException(503, "Search is not set up. Add OneMap credentials to .env.")
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.post(f"{ONEMAP}/auth/post/getToken", json={"email": email, "password": password})
        r.raise_for_status()
    token.update(value=r.json()["access_token"], exp=time.time() + 2 * 86400)
    return token["value"]

@app.get("/api/search")
async def search(q: str = Query(min_length=2, max_length=100)):
    try:
        j = await get_json(f"{ONEMAP}/common/elastic/search",
            headers={"Authorization": await onemap_token()},
            params={"searchVal": q, "returnGeom": "Y", "getAddrDetails": "Y", "pageNum": 1})
        return [dict(name=r["SEARCHVAL"], address=r["ADDRESS"], lat=float(r["LATITUDE"]),
                     lng=float(r["LONGITUDE"])) for r in j.get("results", [])[:6]]
    except (httpx.HTTPError, KeyError, ValueError):
        raise HTTPException(502, "OneMap search failed. Check your credentials or retry.")

@app.get("/api/health")
def health():
    return {"carparks": len(static), "availability_ok": live["ok"]}

app.mount("/", StaticFiles(directory="static", html=True))
