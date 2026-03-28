"""
Enhanced geolocation utilities with distance calculation, maps integration, and route optimization.
"""

import math
from typing import List, Dict, Tuple, Optional
from django.contrib.gis.geos import Point
from django.contrib.gis.measure import Distance
from django.db.models import Q


class GeolocationUtils:
    """Utility class for geolocation operations"""
    
    EARTH_RADIUS_KM = 6371
    EARTH_RADIUS_MILES = 3959
    
    @staticmethod
    def haversine_distance(
        lat1: float,
        lon1: float,
        lat2: float,
        lon2: float,
        unit: str = 'km'
    ) -> float:
        """
        Calculate distance between two coordinates using Haversine formula.
        
        Args:
            lat1: Latitude of first point
            lon1: Longitude of first point
            lat2: Latitude of second point
            lon2: Longitude of second point
            unit: 'km' or 'miles'
        
        Returns:
            Distance in specified unit
        """
        # Convert to radians
        lat1_rad = math.radians(lat1)
        lon1_rad = math.radians(lon1)
        lat2_rad = math.radians(lat2)
        lon2_rad = math.radians(lon2)
        
        # Haversine formula
        dlat = lat2_rad - lat1_rad
        dlon = lon2_rad - lon1_rad
        
        a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        
        # Calculate distance
        radius = GeolocationUtils.EARTH_RADIUS_KM if unit == 'km' else GeolocationUtils.EARTH_RADIUS_MILES
        distance = radius * c
        
        return round(distance, 2)
    
    @staticmethod
    def find_nearby_services(
        queryset,
        latitude: float,
        longitude: float,
        radius_km: float = 10.0,
        max_results: int = 50
    ) -> List[Dict]:
        """
        Find services within a radius of given coordinates.
        
        Args:
            queryset: QuerySet of services with location
            latitude: Center latitude
            longitude: Center longitude
            radius_km: Search radius in kilometers
            max_results: Maximum number of results
        
        Returns:
            List of service dicts with distance
        """
        results = []
        
        for service in queryset:
            if not hasattr(service, 'location'):
                continue
            
            location = service.location
            distance = GeolocationUtils.haversine_distance(
                latitude,
                longitude,
                float(location.latitude),
                float(location.longitude)
            )
            
            if distance <= radius_km:
                service_data = {
                    'service': service,
                    'distance': distance,
                    'latitude': float(location.latitude),
                    'longitude': float(location.longitude),
                }
                results.append(service_data)
        
        # Sort by distance
        results.sort(key=lambda x: x['distance'])
        
        return results[:max_results]
    
    @staticmethod
    def get_bounding_box(
        latitude: float,
        longitude: float,
        radius_km: float
    ) -> Dict[str, float]:
        """
        Get bounding box coordinates for a radius search.
        
        Args:
            latitude: Center latitude
            longitude: Center longitude
            radius_km: Radius in kilometers
        
        Returns:
            Dict with min/max lat/lon
        """
        # Approximate conversion (1 degree ≈ 111 km)
        lat_delta = radius_km / 111.0
        lon_delta = radius_km / (111.0 * math.cos(math.radians(latitude)))
        
        return {
            'min_lat': latitude - lat_delta,
            'max_lat': latitude + lat_delta,
            'min_lon': longitude - lon_delta,
            'max_lon': longitude + lon_delta,
        }
    
    @staticmethod
    def calculate_route_distance(
        waypoints: List[Tuple[float, float]],
        unit: str = 'km'
    ) -> float:
        """
        Calculate total distance for a route with multiple waypoints.
        
        Args:
            waypoints: List of (lat, lon) tuples
            unit: 'km' or 'miles'
        
        Returns:
            Total distance
        """
        if len(waypoints) < 2:
            return 0.0
        
        total_distance = 0.0
        
        for i in range(len(waypoints) - 1):
            lat1, lon1 = waypoints[i]
            lat2, lon2 = waypoints[i + 1]
            distance = GeolocationUtils.haversine_distance(lat1, lon1, lat2, lon2, unit)
            total_distance += distance
        
        return round(total_distance, 2)
    
    @staticmethod
    def get_map_markers(services: List, include_distance: bool = False) -> List[Dict]:
        """
        Generate map markers for services.
        
        Args:
            services: List of service instances
            include_distance: Include distance in marker data
        
        Returns:
            List of marker dicts
        """
        markers = []
        
        for service in services:
            if not hasattr(service, 'location'):
                continue
            
            location = service.location
            marker = {
                'id': service.id,
                'name': service.name,
                'latitude': float(location.latitude),
                'longitude': float(location.longitude),
                'address': location.address,
                'rating': getattr(service, 'rating', 0),
            }
            
            if include_distance and hasattr(service, 'distance'):
                marker['distance'] = service.distance
            
            markers.append(marker)
        
        return markers
    
    @staticmethod
    def optimize_route(
        start_point: Tuple[float, float],
        waypoints: List[Tuple[float, float]],
        end_point: Optional[Tuple[float, float]] = None
    ) -> List[Tuple[float, float]]:
        """
        Optimize route using nearest neighbor algorithm (simple TSP).
        
        Args:
            start_point: Starting (lat, lon)
            waypoints: List of (lat, lon) waypoints
            end_point: Optional ending point
        
        Returns:
            Optimized route as list of points
        """
        if not waypoints:
            return [start_point] + ([end_point] if end_point else [])
        
        # Simple nearest neighbor algorithm
        route = [start_point]
        remaining = waypoints.copy()
        current = start_point
        
        while remaining:
            nearest = min(
                remaining,
                key=lambda p: GeolocationUtils.haversine_distance(
                    current[0], current[1], p[0], p[1]
                )
            )
            route.append(nearest)
            remaining.remove(nearest)
            current = nearest
        
        if end_point and end_point != route[-1]:
            route.append(end_point)
        
        return route
    
    @staticmethod
    def get_directions_url(
        start_lat: float,
        start_lon: float,
        end_lat: float,
        end_lon: float,
        provider: str = 'google'
    ) -> str:
        """
        Generate directions URL for map providers.
        
        Args:
            start_lat: Start latitude
            start_lon: Start longitude
            end_lat: End latitude
            end_lon: End longitude
            provider: 'google' or 'yandex'
        
        Returns:
            Directions URL
        """
        if provider == 'google':
            return (
                f"https://www.google.com/maps/dir/"
                f"{start_lat},{start_lon}/"
                f"{end_lat},{end_lon}"
            )
        elif provider == 'yandex':
            return (
                f"https://yandex.com/maps/?rtext="
                f"{start_lat},{start_lon}~"
                f"{end_lat},{end_lon}"
            )
        else:
            return f"https://www.google.com/maps/dir/{start_lat},{start_lon}/{end_lat},{end_lon}"


class MapIntegration:
    """Map integration helpers"""
    
    @staticmethod
    def get_google_maps_embed_url(
        latitude: float,
        longitude: float,
        zoom: int = 15,
        width: int = 600,
        height: int = 450
    ) -> str:
        """
        Generate Google Maps embed URL.
        
        Args:
            latitude: Map center latitude
            longitude: Map center longitude
            zoom: Zoom level (1-20)
            width: Map width
            height: Map height
        
        Returns:
            Embed URL
        """
        return (
            f"https://www.google.com/maps/embed/v1/place?"
            f"key=YOUR_API_KEY&"
            f"q={latitude},{longitude}&"
            f"zoom={zoom}"
        )
    
    @staticmethod
    def get_leaflet_map_config(
        center_lat: float,
        center_lon: float,
        zoom: int = 13
    ) -> Dict:
        """
        Generate Leaflet.js map configuration.
        
        Args:
            center_lat: Map center latitude
            center_lon: Map center longitude
            zoom: Initial zoom level
        
        Returns:
            Map configuration dict
        """
        return {
            'center': [center_lat, center_lon],
            'zoom': zoom,
            'tileLayer': 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
            'attribution': '&copy; OpenStreetMap contributors'
        }

