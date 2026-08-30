import math
from typing import List, Tuple, Dict, Any, Optional
from shapely.geometry import Point, Polygon, shape

# Earth radius in miles
EARTH_RADIUS_MILES = 3958.8

# Known South Florida landmark coordinates
KNOWN_LOCATIONS: Dict[str, List[float]] = {
    "pembroke pines": [-80.3015, 26.0078],
    "miami": [-80.1918, 25.7617],
    "fort lauderdale": [-80.1384, 26.1194],
    "west palm beach": [-80.0531, 26.7136],
    "hollywood": [-80.1495, 26.0112],
    "boca raton": [-80.0877, 26.3683],
    "coral gables": [-80.2687, 25.7505],
    "hialeah": [-80.2781, 25.8576],
    "homestead": [-80.4776, 25.4687],
    "key west": [-81.7800, 24.5551],
    "portmiami": [-80.1742, 25.7761],
    "cutler bay": [-80.3541, 25.5684],
    "south florida": [-80.2000, 26.0000]
}

def haversine_distance_miles(coord1: List[float], coord2: List[float]) -> float:
    """
    Calculate the great circle distance between two points in miles.
    coord: [lon, lat]
    """
    lon1, lat1 = coord1
    lon2, lat2 = coord2

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = math.sin(delta_phi / 2.0) ** 2 + \
        math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return EARTH_RADIUS_MILES * c

def resolve_location_to_coords(location_str: str) -> Optional[List[float]]:
    """
    Match location name to coordinates or return None.
    """
    cleaned = location_str.strip().lower()
    for loc_name, coords in KNOWN_LOCATIONS.items():
        if loc_name in cleaned or cleaned in loc_name:
            return coords
    return None

def is_point_in_polygon(point_coord: List[float], polygon_coords: List[List[float]]) -> bool:
    """
    Check if [lon, lat] is inside a polygon [[lon, lat], ...]
    """
    try:
        pt = Point(point_coord[0], point_coord[1])
        poly = Polygon(polygon_coords)
        return poly.contains(pt) or poly.touches(pt)
    except Exception:
        return False

def is_point_in_radius(point_coord: List[float], center_coord: List[float], radius_miles: float) -> bool:
    """
    Check if point is within radius in miles of center.
    """
    return haversine_distance_miles(point_coord, center_coord) <= radius_miles

def distance_to_track_miles(coord: List[float], track_points: List[Dict[str, Any]]) -> float:
    """Minimum great-circle distance (miles) from a point to any storm track forecast point."""
    dists = [
        haversine_distance_miles(coord, [tp["lon"], tp["lat"]])
        for tp in track_points
        if "lon" in tp and "lat" in tp
    ]
    return min(dists) if dists else 999.0

def calculate_storm_intersection(features: List[Dict[str, Any]], weather_hazards: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Flag features (jobs or contracts) that either:
      - fall inside an active hazard polygon (storm cone / flood warning area), or
      - are within 60 miles of the storm center, or
      - are within 45 miles of any forecast track point.
    """
    impacted = []
    for feat in features:
        coord = feat.get("coordinates")
        if not coord:
            continue

        for hazard in weather_hazards:
            poly_coords = hazard.get("polygon_coordinates")
            is_inside = False
            if poly_coords:
                is_inside = is_point_in_polygon(coord, poly_coords)

            dist_to_center = 999.0
            if hazard.get("center_coordinates"):
                dist_to_center = haversine_distance_miles(coord, hazard["center_coordinates"])

            dist_to_track = 999.0
            if hazard.get("track_points"):
                dist_to_track = distance_to_track_miles(coord, hazard["track_points"])

            if is_inside or dist_to_center <= 60.0 or dist_to_track <= 45.0:
                impacted.append({
                    "feature_id": feat.get("id"),
                    "feature_title": feat.get("title") or feat.get("project_name") or feat.get("address"),
                    "coordinates": coord,
                    "hazard_id": hazard.get("id"),
                    "hazard_name": hazard.get("name"),
                    "severity": hazard.get("severity"),
                    "distance_miles": round(min(dist_to_center, dist_to_track), 1),
                    "is_in_polygon": is_inside
                })
    return impacted

# ── v1.2 spatial upgrades ──

def circle_to_polygon(center: List[float], radius_miles: float, points: int = 64) -> Polygon:
    """Geodesic-approximate circle polygon for a watch zone."""
    km = radius_miles * 1.60934
    dx = km / (111.32 * math.cos(math.radians(center[1])))
    dy = km / 110.574
    coords = [
        (center[0] + dx * math.cos(2 * math.pi * i / points),
         center[1] + dy * math.sin(2 * math.pi * i / points))
        for i in range(points)
    ]
    return Polygon(coords)

def zone_geometry(wz: Dict[str, Any]) -> Optional[Polygon]:
    """True geometry for a watch zone (polygon or circle)."""
    if wz.get("geometry_type") == "polygon" and wz.get("polygon_coordinates"):
        return Polygon(wz["polygon_coordinates"])
    if wz.get("center"):
        return circle_to_polygon(wz["center"], wz.get("radius_miles", 10))
    return None

def polygons_intersect(zone: Dict[str, Any], hazard_polygon_coords: List[List[float]]) -> Dict[str, Any]:
    """TRUE polygon-polygon intersection (replaces vertex sampling).
    Returns intersection flag + overlap as % of zone area."""
    zg = zone_geometry(zone)
    if zg is None or not hazard_polygon_coords:
        return {"intersects": False, "overlap_pct": 0.0}
    hz = Polygon(hazard_polygon_coords)
    if not zg.intersects(hz):
        return {"intersects": False, "overlap_pct": 0.0}
    overlap_pct = round(100.0 * zg.intersection(hz).area / zg.area, 2)
    return {"intersects": True, "overlap_pct": overlap_pct}

# H3 indexing (resolution 9 ~ 0.1 km^2 cells)
try:
    import h3 as _h3
    _H3_AVAILABLE = True
except ImportError:
    _H3_AVAILABLE = False

H3_RESOLUTION = 9

def h3_index_of(coord: List[float]) -> Optional[str]:
    """H3 cell for [lon, lat] at resolution 9."""
    if not _H3_AVAILABLE:
        return None
    return _h3.latlng_to_cell(coord[1], coord[0], H3_RESOLUTION)

def h3_cells_for_zone(wz: Dict[str, Any], max_cells: int = 5000) -> List[str]:
    """H3 cover of a watch zone, capped for safety."""
    if not _H3_AVAILABLE:
        return []
    zg = zone_geometry(wz)
    if zg is None:
        return []
    poly = _h3.LatLngPoly([(lat, lon) for lon, lat in zg.exterior.coords])
    cells = _h3.polygon_to_cells(poly, H3_RESOLUTION)
    return list(cells)[:max_cells]
