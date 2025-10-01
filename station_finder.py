#!/usr/bin/env python3
"""
AI Station Finder - Uses AI to find local radio stations based on location
"""
import logging
import requests
from typing import List, Dict, Optional
import json

logger = logging.getLogger(__name__)


class StationFinder:
    """Find local radio stations using location and AI"""
    
    # Radio Reference database - common US frequencies by service
    EMERGENCY_SERVICES = {
        'police_vhf': (154.000, 156.000),
        'fire_vhf': (154.000, 156.000),
        'ems': (155.000, 156.000),
        'police_uhf': (453.000, 454.000),
        'fire_uhf': (453.000, 454.000),
        'police_800': (851.000, 870.000),
        'fire_800': (851.000, 870.000)
    }
    
    BROADCAST = {
        'fm_radio': (88.0, 108.0),
        'am_radio': (0.530, 1.700),  # in MHz
        'weather': (162.400, 162.550)
    }
    
    AVIATION = {
        'tower': (118.000, 137.000),
        'atis': (118.000, 137.000),
        'ground': (118.000, 137.000),
        'approach': (118.000, 137.000)
    }
    
    # Common FM stations by market (example data - would be expanded)
    MAJOR_MARKETS = {
        'lafayette_la': [
            {'name': 'KRVS 88.7 FM', 'freq': 88.7, 'desc': 'NPR, News & Jazz'},
            {'name': 'KXKC 99.1 FM', 'freq': 99.1, 'desc': 'Classic Rock'},
            {'name': 'KROF 96.5 FM', 'freq': 96.5, 'desc': 'Country'},
            {'name': 'KPEL 1420 AM / 96.5 FM', 'freq': 96.5, 'desc': 'News/Talk'},
            {'name': 'KMDL 97.3 FM', 'freq': 97.3, 'desc': 'Adult Contemporary'},
        ],
        'new_orleans_la': [
            {'name': 'WWOZ 90.7 FM', 'freq': 90.7, 'desc': 'Jazz & Heritage'},
            {'name': 'WWL 870 AM', 'freq': 0.870, 'desc': 'News/Talk'},
            {'name': 'WTIX 94.3 FM', 'freq': 94.3, 'desc': 'Classic Rock'},
        ]
    }
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize with optional AI API key"""
        self.api_key = api_key
        logger.info("Station Finder initialized")
    
    def find_by_location(self, location: str) -> List[Dict]:
        """Find stations for a given location (zip, city, or coordinates)"""
        logger.info(f"Finding stations for location: {location}")
        
        stations = []
        
        # Try to match to major markets
        location_lower = location.lower().replace(',', '').replace(' ', '_')
        for market, market_stations in self.MAJOR_MARKETS.items():
            if any(part in market for part in location_lower.split('_')):
                stations.extend(market_stations)
                logger.info(f"Matched market: {market}, found {len(market_stations)} stations")
        
        # Add emergency services for the area
        stations.extend(self._get_emergency_stations(location))
        
        # Add NOAA weather
        stations.extend(self._get_weather_stations(location))
        
        # If AI is available and we want more comprehensive results
        if self.api_key and len(stations) < 5:
            ai_stations = self._find_with_ai(location)
            stations.extend(ai_stations)
        
        return stations
    
    def find_by_zip(self, zip_code: str) -> List[Dict]:
        """Find stations by ZIP code"""
        logger.info(f"Finding stations for ZIP: {zip_code}")
        
        # Map common ZIP prefixes to markets
        zip_markets = {
            '705': 'lafayette_la',
            '700': 'new_orleans_la',
            '701': 'new_orleans_la',
        }
        
        zip_prefix = zip_code[:3] if len(zip_code) >= 3 else zip_code
        market = zip_markets.get(zip_prefix, '')
        
        if market and market in self.MAJOR_MARKETS:
            return self.find_by_location(market.replace('_', ' '))
        
        return self.find_by_location(zip_code)
    
    def _get_emergency_stations(self, location: str) -> List[Dict]:
        """Get common emergency service frequencies"""
        logger.info(f"Getting emergency stations for {location}")
        
        stations = []
        
        # Lafayette area emergency frequencies
        if 'lafayette' in location.lower() or location.startswith('705'):
            stations = [
                {'name': 'Scott Police Dispatch', 'freq': 155.025, 'desc': 'VHF Public Safety', 'type': 'police'},
                {'name': 'Fire Department Paging', 'freq': 154.220, 'desc': 'VHF Fire', 'type': 'fire'},
                {'name': 'Carencro VFD', 'freq': 154.085, 'desc': 'VHF Fire', 'type': 'fire'},
                {'name': 'Parish Sheriff', 'freq': 854.9625, 'desc': '800MHz Trunked', 'type': 'police'},
                {'name': 'Lafayette Police', 'freq': 855.2125, 'desc': '800MHz Trunked', 'type': 'police'},
                {'name': 'Lafayette Fire', 'freq': 855.4625, 'desc': '800MHz Trunked', 'type': 'fire'},
                {'name': 'UL Lafayette Police', 'freq': 866.5125, 'desc': '800MHz', 'type': 'police'},
                {'name': 'Emergency Operations', 'freq': 866.0125, 'desc': '800MHz', 'type': 'emergency'},
            ]
        
        return stations
    
    def _get_weather_stations(self, location: str) -> List[Dict]:
        """Get NOAA weather radio frequencies"""
        # NOAA frequencies (example - would be location-specific)
        return [
            {'name': 'NOAA Weather Radio', 'freq': 162.475, 'desc': 'All-hazard warnings', 'type': 'weather'},
            {'name': 'NOAA Weather Radio 2', 'freq': 162.550, 'desc': 'All-hazard warnings', 'type': 'weather'},
        ]
    
    def _find_with_ai(self, location: str) -> List[Dict]:
        """Use AI to find additional stations (requires API key)"""
        if not self.api_key:
            return []
        
        logger.info(f"Using AI to find stations for {location}")
        
        # This would integrate with OpenAI/Claude API
        # For now, return empty list
        # In production, you'd make an API call here
        
        try:
            # Example AI prompt structure:
            prompt = f"""List popular radio stations in {location}.
            Include FM radio, emergency services (police/fire), NOAA weather.
            Format: name, frequency (MHz), description.
            Return as JSON array."""
            
            # API call would go here
            # response = openai.ChatCompletion.create(...)
            
            return []  # Placeholder
        except Exception as e:
            logger.error(f"AI station finding failed: {e}")
            return []
    
    def get_all_emergency(self) -> Dict[str, List[Dict]]:
        """Get all emergency service frequency ranges"""
        result = {}
        for service, (start, end) in self.EMERGENCY_SERVICES.items():
            result[service] = {
                'start': start,
                'end': end,
                'description': f"{service.replace('_', ' ').title()} Band"
            }
        return result
    
    def get_aviation_frequencies(self) -> Dict[str, Dict]:
        """Get aviation frequency ranges"""
        result = {}
        for service, (start, end) in self.AVIATION.items():
            result[service] = {
                'start': start,
                'end': end,
                'description': f"Aviation {service.title()}"
            }
        return result
    
    def search_stations(self, query: str) -> List[Dict]:
        """Search for stations by name or type"""
        logger.info(f"Searching stations: {query}")
        
        query_lower = query.lower()
        results = []
        
        # Search through all markets
        for market, stations in self.MAJOR_MARKETS.items():
            for station in stations:
                if (query_lower in station['name'].lower() or
                    query_lower in station['desc'].lower()):
                    results.append(station)
        
        return results


def get_coordinates_from_zip(zip_code: str) -> Optional[Dict[str, float]]:
    """Get lat/long from ZIP code using free API"""
    try:
        # Using free ZIP code API
        url = f"https://api.zippopotam.us/us/{zip_code}"
        response = requests.get(url, timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            if 'places' in data and len(data['places']) > 0:
                place = data['places'][0]
                return {
                    'lat': float(place['latitude']),
                    'lon': float(place['longitude']),
                    'city': place['place name'],
                    'state': place['state abbreviation']
                }
    except Exception as e:
        logger.error(f"Error getting coordinates for ZIP {zip_code}: {e}")
    
    return None
