import os
import sys
import json
import random
import requests
from shapely.geometry import shape, Point, MultiPolygon
from shapely.prepared import prep

class GeoManager:
    GEOJSON_URL = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson"
    CACHE_FILE = "ne_110m_admin_0_countries.geojson"

    def __init__(self):
        self.country_shapes = {}
        self._load_geojson()

    def _load_geojson(self):
        """Downloads or loads cached GeoJSON and parses shapes."""
        # Helper for PyInstaller path
        def resource_path(relative_path):
            try:
                base_path = sys._MEIPASS
            except Exception:
                base_path = os.path.abspath(".")
            return os.path.join(base_path, relative_path)

        # Ensure assets folder exists
        cache_path = resource_path(self.CACHE_FILE)
        
        if not os.path.exists(cache_path):
            print(f"Downloading GeoJSON from {self.GEOJSON_URL}...")
            try:
                response = requests.get(self.GEOJSON_URL, timeout=10)
                if response.status_code == 200:
                    with open(cache_path, "wb") as f:
                        f.write(response.content)
                else:
                    print(f"Failed to download GeoJSON: {response.status_code}")
                    return
            except Exception as e:
                print(f"Error downloading GeoJSON: {e}")
                return

        # Parse GeoJSON
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            for feature in data.get("features", []):
                props = feature.get("properties", {})
                geometry = feature.get("geometry")
                
                if not geometry:
                    continue

                # Get names
                name = props.get("NAME")
                name_long = props.get("NAME_LONG")
                admin = props.get("ADMIN")
                iso_a2 = props.get("ISO_A2")
                
                # Create Shapely shape
                poly = shape(geometry)
                
                # Optimize for containment checks
                # prep_poly = prep(poly) # Optional optimization
                
                # Register under multiple keys for better matching
                if name: self.country_shapes[name] = poly
                if name_long: self.country_shapes[name_long] = poly
                if admin: self.country_shapes[admin] = poly
                
                # Manual aliases for common datasets
                if "United States" in [name, name_long, admin]:
                    self.country_shapes["USA"] = poly
                    self.country_shapes["US"] = poly
                if "Russian Federation" in [name, name_long, admin]:
                    self.country_shapes["Russia"] = poly
                if "Korea, Dem. Rep." in [name, name_long, admin]:
                    self.country_shapes["North Korea"] = poly
                if "Korea, Rep." in [name, name_long, admin]:
                    self.country_shapes["South Korea"] = poly
                if "Iran (Islamic Republic of)" in [name, name_long, admin]:
                    self.country_shapes["Iran"] = poly

        except Exception as e:
            print(f"Error parsing GeoJSON: {e}")

    def _get_polygon(self, country_name):
        """Helper to find polygon by name with normalization."""
        poly = self.country_shapes.get(country_name)
        
        # Try case-insensitive lookup
        if not poly:
            for key, val in self.country_shapes.items():
                if key.lower() == country_name.lower():
                    poly = val
                    return poly
        return poly

    def get_central_point(self, country_name):
        """
        Returns a visual central point (lat, lon) guaranteed to be inside the country.
        Uses representative_point() instead of centroid.
        """
        poly = self._get_polygon(country_name)
        
        if not poly:
            return None
            
        point = poly.representative_point()
        return point.y, point.x

    def get_random_point_in_country(self, country_name, max_attempts=100):
        """
        Generates a random (lat, lon) within the requested country's borders.
        Returns (lat, lon) or (0, 0) if not found/failed.
        """
        poly = self._get_polygon(country_name)
        
        if not poly:
            print(f"Warning: Country shape not found for '{country_name}'")
            return None 

        min_x, min_y, max_x, max_y = poly.bounds
        
        is_usa = "united states" in country_name.lower() or "usa" in country_name.lower() or "us" == country_name.lower()

        for _ in range(max_attempts):
            lon = random.uniform(min_x, max_x)
            lat = random.uniform(min_y, max_y)
            
            # --- USA MAINLAND FILTER ---
            # Exclude Alaska (Lat > 50) and Hawaii/Islands (Lon < -128)
            if is_usa:
                if lat > 50 or lon < -128:
                    continue
            # ---------------------------
            
            point = Point(lon, lat)
            
            if poly.contains(point):
                return lat, lon
                
        print(f"Warning: Could not find point within {country_name} after {max_attempts} attempts.")
        return poly.representative_point().y, poly.representative_point().x # Fallback to central point
