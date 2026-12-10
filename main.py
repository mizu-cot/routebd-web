import json
import os
from typing import List, Optional
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

app = FastAPI(title="RouteBD API")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(BASE_DIR, "data", "routes_seed.json"), encoding="utf-8") as f:
    SEED_DATA = json.load(f)

with open(os.path.join(BASE_DIR, "data", "emergency.json"), encoding="utf-8") as f:
    EMERGENCY_DATA = json.load(f)

# In-memory store initialized from seed (connect Vercel Postgres/Supabase for permanent persistence)
DB = {
    "cities": list(SEED_DATA["cities"]),
    "stops": dict(SEED_DATA["stops"]),
    "routes": list(SEED_DATA["routes"]),
}

UA = {"User-Agent": "RouteBD-Web/1.0 (Open-Source Bangladesh Transit Guide)"}


class NewRouteRequest(BaseModel):
    city: str = "Dhaka"
    mode: str
    name: str
    fare_min: int
    fare_max: Optional[int] = None
    stops: List[str]
    notes: Optional[str] = ""


def compute_mrt_fare(stops_count: int) -> int:
    if stops_count <= 1:
        return 20
    return min(100, 20 + (stops_count - 1) * 10)


async def geocode_stop(stop_name: str, city: str) -> Optional[List[float]]:
    if stop_name in DB["stops"] and DB["stops"][stop_name]:
        return DB["stops"][stop_name]
    url = "https://nominatim.openstreetmap.org/search"
    params = {"q": f"{stop_name}, {city}, Bangladesh", "format": "json", "limit": 1}
    async with httpx.AsyncClient(timeout=10) as client:
        try:
            res = await client.get(url, params=params, headers=UA)
            data = res.json()
            if data:
                coords = [float(data[0]["lat"]), float(data[0]["lon"])]
                DB["stops"][stop_name] = coords
                return coords
        except Exception:
            return None
    return None


async def build_route_geometry(coords: List[List[float]], mode: str) -> List[List[float]]:
    if len(coords) < 2 or mode == "Metrorail":
        return coords
    waypoints = ";".join(f"{pt[1]},{pt[0]}" for pt in coords)
    url = f"https://router.project-osrm.org/route/v1/driving/{waypoints}"
    async with httpx.AsyncClient(timeout=12) as client:
        try:
            res = await client.get(url, params={"overview": "simplified", "geometries": "geojson"})
            data = res.json()
            if data.get("routes"):
                return [[c[1], c[0]] for c in data["routes"][0]["geometry"]["coordinates"]]
        except Exception:
            pass
    return coords


@app.get("/api/bootstrap")
def get_bootstrap():
    return {
        "cities": DB["cities"],
        "stops": DB["stops"],
        "emergency": EMERGENCY_DATA,
    }


@app.get("/api/search")
async def search_routes(city: str, start: str, end: str, gender: str = "Male"):
    if start == end:
        raise HTTPException(status_code=400, detail="Start and destination cannot be the same.")

    matches = []
    for r in DB["routes"]:
        if r["city"].lower() != city.lower() and city == "Dhaka":
            continue
        stops = r["stops"]
        if start in stops and end in stops:
            i1, i2 = stops.index(start), stops.index(end)
            segment = stops[i1 : i2 + 1] if i1 <= i2 else list(reversed(stops[i2 : i1 + 1]))
            hop_count = len(segment) - 1

            if r["mode"] == "Metrorail":
                fare_text = f"৳{compute_mrt_fare(hop_count)} (10% off with MRT/Rapid Pass)"
                sort_fare = compute_mrt_fare(hop_count)
            else:
                f_min = r["fare_min"]
                f_max = r.get("fare_max") or f_min
                fare_text = f"৳{f_min}" if f_min == f_max else f"৳{f_min} – ৳{f_max}"
                sort_fare = f_min

            bullets = list(r.get("highlights", []))
            if gender == "Female":
                if r["mode"] == "Metrorail":
                    bullets.insert(0, "Female Commuter Tip: Board the dedicated Women-Only coach at the designated platform zone.")
                elif r["mode"] == "Bus":
                    bullets.insert(0, "Female Commuter Tip: Ask for the mandatory reserved female seats near the front entrance.")
                else:
                    bullets.insert(0, "Female Commuter Tip: Front seat beside the driver is typically reserved/safer for female passengers.")

            seg_coords = [DB["stops"][s] for s in segment if DB["stops"].get(s)]
            geometry = await build_route_geometry(seg_coords, r["mode"])

            matches.append({
                "id": r["id"],
                "mode": r["mode"],
                "name": r["name"],
                "fare_text": fare_text,
                "sort_fare": sort_fare,
                "stops_count": hop_count,
                "segment_stops": segment,
                "bullets": bullets,
                "source": r.get("source", "Community"),
                "verified": r.get("verified", False),
                "geometry": geometry,
                "stop_markers": [{"name": s, "coords": DB["stops"][s]} for s in segment if DB["stops"].get(s)],
            })

    matches.sort(key=lambda x: x["sort_fare"])
    return {"matches": matches}


@app.post("/api/routes")
async def add_route(payload: NewRouteRequest):
    clean_stops = [s.strip() for s in payload.stops if s.strip()]
    if len(clean_stops) < 2:
        raise HTTPException(status_code=400, detail="Please enter at least 2 stops in sequence.")

    if payload.city not in DB["cities"]:
        DB["cities"].append(payload.city)

    resolved_coords = []
    for stop in clean_stops:
        pt = await geocode_stop(stop, payload.city)
        if pt:
            resolved_coords.append(pt)

    geometry = await build_route_geometry(resolved_coords, payload.mode)
    new_entry = {
        "id": f"user-{len(DB['routes']) + 1}",
        "city": payload.city,
        "mode": payload.mode,
        "name": payload.name.strip(),
        "fare_min": payload.fare_min,
        "fare_max": payload.fare_max or payload.fare_min,
        "stops": clean_stops,
        "highlights": [payload.notes.strip()] if payload.notes and payload.notes.strip() else [
            "Added by community contributor (fare and stops subject to verification)"
        ],
        "source": "Community Contributor (No-Signup)",
        "verified": False,
    }
    DB["routes"].append(new_entry)
    return {"status": "created", "route": new_entry, "geometry": geometry}


app.mount("/", StaticFiles(directory=os.path.join(BASE_DIR, "public"), html=True), name="static")
