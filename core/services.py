import requests
import logging

logger = logging.getLogger(__name__)

def geocode(location_str):
    """
    Given a location string (e.g. "New York, NY"), returns a (lat, lon) tuple.
    Uses Nominatim API. Note: Nominatim requires a user-agent.
    """
    url = "https://nominatim.openstreetmap.org/search"
    params = {
        "q": location_str,
        "format": "json",
        "limit": 1
    }
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }
    try:
        response = requests.get(url, params=params, headers=headers)
        response.raise_for_status()
        data = response.json()
        if not data:
            return None
        return float(data[0]["lat"]), float(data[0]["lon"])
    except Exception as e:
        logger.error(f"Error geocoding {location_str}: {e}")
        return None

def get_route(waypoints):
    """
    waypoints: list of (lat, lon) tuples. e.g. [(lat1, lon1), (lat2, lon2), (lat3, lon3)]
    Returns a dict with total distance (meters), duration (seconds), and route geometry.
    Uses OSRM API.
    """
    if len(waypoints) < 2:
        return None
    
    # OSRM expects lon,lat order
    coords_str = ";".join([f"{lon},{lat}" for lat, lon in waypoints])
    url = f"http://router.project-osrm.org/route/v1/driving/{coords_str}"
    params = {
        "overview": "full",
        "geometries": "geojson"
    }
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        if data.get("code") != "Ok":
            return None
        
        route = data["routes"][0]
        return {
            "distance": route["distance"],
            "duration": route["duration"],
            "geometry": route["geometry"],
            "legs": route["legs"]
        }
    except Exception as e:
        logger.error(f"Error fetching route: {e}")
        return None
