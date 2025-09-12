import requests
from datetime import datetime
import pytz
import logging
from config.settings import settings

logger = logging.getLogger(__name__)

class EnergyDashboardAPI:
    """Client for Energy Dashboard UK API"""
    
    def __init__(self):
        self.api_key = settings.ENERGY_DASHBOARD_API_KEY
        self.base_url = "https://api.energydashboard.co.uk"
        self.headers = {
            "x-api-key": self.api_key,
            "Content-Type": "application/json"
        }
        
    def _make_request(self, endpoint, params=None):
        """Make authenticated request to Energy Dashboard API"""
        try:
            url = f"{self.base_url}/{endpoint}"
            response = requests.get(
                url, 
                headers=self.headers, 
                params=params,
                timeout=settings.REQUEST_TIMEOUT
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Energy Dashboard API error for {endpoint}: {e}")
            raise
            
    def get_grid_data(self):
        """Get comprehensive UK electricity grid data from Energy Dashboard API"""
        try:
            logger.info("Fetching live UK grid data from Energy Dashboard API")
            
            # Fetch all three endpoints
            generation_data = self._make_request("generation/latest/five-minute", {"show_imports": "true"})
            carbon_data = self._make_request("carbon-intensity/latest", {"show_breakdown": "true"})
            demand_data = self._make_request("demand/latest", {"show_exports": "true"})
            
            # Extract results
            generation = generation_data['results'][0] if generation_data['results'] else {}
            carbon = carbon_data['results'][0] if carbon_data['results'] else {}
            demand = demand_data['results'][0] if demand_data['results'] else {}
            
            # Transform to match existing structure
            grid_data = self._transform_data(generation, carbon, demand)
            
            logger.info(f"Successfully fetched Energy Dashboard data - Demand: {grid_data['summary'].get('demand', 'N/A')} GW")
            return grid_data
            
        except Exception as e:
            logger.error(f"Error fetching Energy Dashboard data: {e}")
            raise
            
    def _transform_data(self, generation, carbon, demand):
        """Transform Energy Dashboard data to match existing structure"""
        
        # Convert MW to GW
        total_generation = generation.get('generation', 0) / 1000
        actual_demand = demand.get('actualGross', 0) / 1000
        
        # Extract generation mix
        gen_mix = generation.get('generationMix', {})
        gen_type = generation.get('generationType', {})
        
        # Calculate percentages
        def calc_percentage(value, total):
            return round((value / total * 100), 1) if total > 0 else 0
        
        # Build summary data
        summary_data = {
            'generation': round(total_generation, 2),
            'demand': round(actual_demand, 2),
            'emissions': carbon.get('carbonIntensity', 0),
            'transfers': round((demand.get('exports', 0) - gen_mix.get('imports', 0)) / 1000, 2)
        }
        
        # Build generation breakdown with percentages
        generation_data = {
            'fossil_fuels': {},
            'renewables': {},
            'other': {},
            'storage': {},
            'totals': {}
        }
        
        # Process each source
        for source, mw_value in gen_mix.items():
            if source == 'imports':
                continue
                
            gw_value = mw_value / 1000
            percentage = calc_percentage(mw_value, generation.get('generation', 1))
            
            source_data = {
                'capacity': round(gw_value, 2),
                'percentage': percentage
            }
            
            # Categorize sources
            if source in ['gas', 'coal', 'oil']:
                generation_data['fossil_fuels'][source] = source_data
            elif source in ['wind', 'solar', 'hydro']:
                generation_data['renewables'][source] = source_data
            elif source in ['nuclear', 'biomass', 'misc']:
                generation_data['other'][source] = source_data
            elif source in ['pumpedStorage', 'battery']:
                storage_name = 'pumped' if source == 'pumpedStorage' else source
                generation_data['storage'][storage_name] = source_data
                
        # Calculate totals
        total_renewables = gen_type.get('renewables', 0) / 1000
        total_fossil = gen_type.get('fossilFuels', 0) / 1000
        total_other = (gen_type.get('lowCarbon', 0) + gen_type.get('other', 0)) / 1000
        
        generation_data['totals'] = {
            'renewables': round(total_renewables, 2),
            'fossil_fuels': round(total_fossil, 2),
            'other': round(total_other, 2),
            'storage': round(sum(s['capacity'] for s in generation_data['storage'].values()), 2),
            'total': round(total_generation, 2),
            'renewable_percentage': calc_percentage(total_renewables * 1000, generation.get('generation', 1))
        }
        
        # Build interconnector data
        interconnector_data = {
            'total_imports': round(gen_mix.get('imports', 0) / 1000, 2),
            'total_exports': round(demand.get('exports', 0) / 1000, 2),
            'flows': {},
            'net_position': 0
        }
        
        # Process imports
        imports_breakdown = generation.get('importsBreakdown', {})
        for interconnector, mw_value in imports_breakdown.items():
            if mw_value > 0:
                country = self._extract_country(interconnector)
                if country not in interconnector_data['flows']:
                    interconnector_data['flows'][country] = {
                        'capacity': 0,
                        'percentage': 0,
                        'direction': 'import'
                    }
                interconnector_data['flows'][country]['capacity'] += mw_value / 1000
                
        # Process exports
        exports_breakdown = demand.get('exportsBreakdown', {})
        for interconnector, mw_value in exports_breakdown.items():
            if mw_value > 0:
                country = self._extract_country(interconnector)
                if country not in interconnector_data['flows']:
                    interconnector_data['flows'][country] = {
                        'capacity': 0,
                        'percentage': 0,
                        'direction': 'export'
                    }
                else:
                    # Net off imports
                    interconnector_data['flows'][country]['capacity'] -= mw_value / 1000
                    if interconnector_data['flows'][country]['capacity'] < 0:
                        interconnector_data['flows'][country]['direction'] = 'export'
                        interconnector_data['flows'][country]['capacity'] = abs(interconnector_data['flows'][country]['capacity'])
                        
        # Round interconnector values and calculate percentages
        total_transfers = interconnector_data['total_imports'] + interconnector_data['total_exports']
        for country, data in interconnector_data['flows'].items():
            data['capacity'] = round(data['capacity'], 2)
            data['percentage'] = calc_percentage(data['capacity'], total_transfers)
            
        interconnector_data['net_position'] = round(
            interconnector_data['total_imports'] - interconnector_data['total_exports'], 2
        )
        
        # Combine all data
        return {
            'timestamp': generation.get('datetimeStart', datetime.now(pytz.UTC).isoformat()),
            'summary': summary_data,
            'generation': generation_data,
            'interconnectors': interconnector_data,
            'source': 'energydashboard.co.uk',
            'data_quality': 'api',
            'is_forecast': generation.get('isForecast', False)
        }
        
    def _extract_country(self, interconnector_name):
        """Extract country name from interconnector identifier"""
        mappings = {
            'french': 'france',
            'dutch': 'netherlands',
            'irish': 'ireland',
            'northernIrish': 'northern_ireland',
            'norwegian': 'norway',
            'belgian': 'belgium',
            'danish': 'denmark'
        }
        
        # Extract country from name
        for key, country in mappings.items():
            if key.lower() in interconnector_name.lower():
                return country
                
        # Specific interconnector mappings
        specific_mappings = {
            'ifa': 'france',
            'ifa2': 'france',
            'elec': 'france',
            'ned': 'netherlands',
            'ew': 'ireland',
            'grnl': 'ireland',
            'irl': 'northern_ireland',
            'nsl': 'norway',
            'nem': 'belgium',
            'vkl': 'denmark'
        }
        
        for key, country in specific_mappings.items():
            if key.lower() in interconnector_name.lower():
                return country
                
        return interconnector_name.lower()

# Convenience function for backward compatibility
def get_grid_data():
    """Get grid data from Energy Dashboard API"""
    api = EnergyDashboardAPI()
    return api.get_grid_data()