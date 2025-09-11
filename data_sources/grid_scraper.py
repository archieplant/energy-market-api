import requests
from bs4 import BeautifulSoup
import re
from datetime import datetime
import pytz
import logging
from config.settings import settings

logger = logging.getLogger(__name__)

def get_grid_data():
    """Scrape comprehensive UK electricity grid data from grid.iamkate.com"""
    try:
        logger.info("Fetching live UK grid data from grid.iamkate.com")
        
        session = requests.Session()
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        })
        
        response = session.get(settings.GRID_URL, timeout=settings.REQUEST_TIMEOUT)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Extract main summary data
        summary_data = _extract_summary_data(soup)
        
        # Extract generation breakdown
        generation_data = _extract_generation_data(soup)
        
        # Extract interconnector data
        interconnector_data = _extract_interconnector_data(soup)
        
        # Combine all data
        grid_data = {
            'timestamp': datetime.now(pytz.UTC).isoformat(),
            'summary': summary_data,
            'generation': generation_data,
            'interconnectors': interconnector_data,
            'source': 'grid.iamkate.com',
            'data_quality': 'live'
        }
        
        logger.info(f"Successfully scraped grid data - Demand: {summary_data.get('demand', 'N/A')} GW")
        return grid_data
        
    except Exception as e:
        logger.error(f"Error fetching grid data: {e}")
        raise

def _extract_summary_data(soup):
    """Extract main summary values (demand, generation, price, etc.)"""
    summary = {}
    
    try:
        # Look for the current generation data in the main generation section
        generation_section = soup.find('section', id='generation')
        if generation_section:
            pie_chart = generation_section.find('div', class_='pie-chart')
            if pie_chart:
                svg = pie_chart.find('svg')
                if svg and svg.has_attr('data-power'):
                    summary['generation'] = float(svg['data-power'])
                    logger.info(f"Extracted generation: {summary['generation']} GW")
        
        # Look for demand in the status section  
        status_section = soup.find('div', id='status')
        if status_section:
            # Look for the "Demand" dt element and get the next dd element
            demand_dt = status_section.find('dt', string=re.compile(r'Demand'))
            if demand_dt and demand_dt.find_next_sibling('dd'):
                demand_dd = demand_dt.find_next_sibling('dd')
                demand_text = demand_dd.get_text()
                demand_match = re.search(r'(\d+\.?\d+)', demand_text)
                if demand_match:
                    summary['demand'] = float(demand_match.group(1))
                    logger.info(f"Extracted demand: {summary['demand']} GW")
        
        # If demand not found in status, look in spans with GW values
        if 'demand' not in summary:
            gw_spans = soup.find_all('span', string=re.compile(r'\d+\.\d+'))
            for span in gw_spans:
                parent_text = span.parent.get_text() if span.parent else ''
                if 'GW' in parent_text and span.string:
                    value = float(span.string)
                    # This is likely the demand value if it's larger than generation
                    if value > summary.get('generation', 0):
                        summary['demand'] = value
                        logger.info(f"Extracted demand from span: {summary['demand']} GW")
                        break
        
        # Extract price - look for £ followed by numbers and /MWh
        price_pattern = r'£(\d+\.?\d*)'
        price_text = soup.get_text()
        price_match = re.search(price_pattern, price_text)
        if price_match:
            summary['price'] = float(price_match.group(1))
            logger.info(f"Extracted price: £{summary['price']}/MWh")
        
        # Extract emissions - look for numbers followed by g/kWh
        emissions_pattern = r'(\d+)g/kWh'
        emissions_match = re.search(emissions_pattern, price_text)
        if emissions_match:
            summary['emissions'] = int(emissions_match.group(1))
            logger.info(f"Extracted emissions: {summary['emissions']}g/kWh")
        
        # Estimate transfers based on difference between demand and generation
        if 'demand' in summary and 'generation' in summary:
            summary['transfers'] = summary['demand'] - summary['generation']
            logger.info(f"Calculated transfers: {summary['transfers']} GW")
    
    except Exception as e:
        logger.error(f"Error extracting summary data: {e}")
    
    return summary

def _extract_generation_data(soup):
    """Extract generation breakdown by source"""
    generation = {
        'fossil_fuels': {},
        'renewables': {},
        'other': {},
        'storage': {},
        'totals': {}
    }
    
    try:
        # Look for the FIRST SVG pie chart with data attributes (current live data)
        generation_section = soup.find('section', id='generation')
        if generation_section:
            svg = generation_section.find('svg')
            if svg:
                logger.info(f"Found SVG with total generation: {svg.get('data-power', 'N/A')} GW")
                
                # Extract each energy source from SVG paths
                paths = svg.find_all('path')
                for path in paths:
                    if path.has_attr('class') and path.has_attr('data-power'):
                        source_class = path['class'][0] if isinstance(path['class'], list) else path['class']
                        power = float(path['data-power'])
                        percentage = float(path['data-percentage']) if path.has_attr('data-percentage') else 0
                        
                        logger.info(f"Extracted {source_class}: {power} GW ({percentage}%)")
                        
                        source_data = {
                            'capacity': power,
                            'percentage': percentage
                        }
                        
                        # Categorize sources
                        if source_class in ['gas', 'coal', 'oil']:
                            generation['fossil_fuels'][source_class] = source_data
                        elif source_class in ['wind', 'solar', 'hydro']:
                            generation['renewables'][source_class] = source_data
                        elif source_class in ['nuclear', 'biomass']:
                            generation['other'][source_class] = source_data
                        elif source_class in ['pumped', 'battery', 'storage']:
                            generation['storage'][source_class] = source_data
        
        # Calculate totals
        total_renewables = sum(
            item.get('capacity', 0) for item in generation['renewables'].values()
        )
        total_fossil = sum(
            item.get('capacity', 0) for item in generation['fossil_fuels'].values()  
        )
        total_other = sum(
            item.get('capacity', 0) for item in generation['other'].values()
        )
        total_storage = sum(
            item.get('capacity', 0) for item in generation['storage'].values()
        )
        
        # Use the "renewables" aggregate from SVG if available (more accurate)
        renewables_path = None
        fossils_path = None
        others_path = None
        
        # Look for aggregate paths in SVG
        if generation_section:
            svg = generation_section.find('svg')
            if svg:
                paths = svg.find_all('path')
                for path in paths:
                    if path.has_attr('class') and path.has_attr('data-power'):
                        path_class = path['class'][0] if isinstance(path['class'], list) else path['class']
                        if path_class == 'renewables':
                            renewables_path = {
                                'capacity': float(path['data-power']),
                                'percentage': float(path['data-percentage'])
                            }
                        elif path_class == 'fossils':
                            fossils_path = {
                                'capacity': float(path['data-power']),
                                'percentage': float(path['data-percentage'])
                            }
                        elif path_class == 'others':
                            others_path = {
                                'capacity': float(path['data-power']),
                                'percentage': float(path['data-percentage'])
                            }
        
        generation['totals'] = {
            'renewables': renewables_path['capacity'] if renewables_path else total_renewables,
            'fossil_fuels': fossils_path['capacity'] if fossils_path else total_fossil, 
            'other': others_path['capacity'] if others_path else total_other,
            'storage': total_storage,
            'total': total_renewables + total_fossil + total_other + total_storage,
            'renewable_percentage': renewables_path['percentage'] if renewables_path else 0
        }
        
        logger.info(f"Final totals - Renewables: {generation['totals']['renewables']} GW ({generation['totals']['renewable_percentage']}%)")
    
    except Exception as e:
        logger.error(f"Error extracting generation data: {e}")
    
    return generation

def _extract_interconnector_data(soup):
    """Extract interconnector import/export data"""
    interconnectors = {
        'total_imports': 0,
        'total_exports': 0,
        'flows': {},
        'net_position': 0
    }
    
    try:
        # Look for interconnector data in the SVG
        generation_section = soup.find('section', id='generation')
        if generation_section:
            svg = generation_section.find('svg')
            if svg:
                paths = svg.find_all('path')
                for path in paths:
                    if path.has_attr('class') and path.has_attr('data-power'):
                        source_class = path['class'][0] if isinstance(path['class'], list) else path['class']
                        # Common interconnector names
                        if source_class in ['belgium', 'denmark', 'france', 'ireland', 'netherlands', 'norway', 
                                          'northern-ireland', 'eleclink', 'ifa', 'ifa2', 'britned', 'nemo', 'viking']:
                            power = float(path['data-power'])
                            percentage = float(path['data-percentage']) if path.has_attr('data-percentage') else 0
                            
                            # Map technical names to country names
                            country_map = {
                                'eleclink': 'france',
                                'ifa': 'france', 
                                'ifa2': 'france',
                                'britned': 'netherlands',
                                'nemo': 'belgium',
                                'viking': 'denmark',
                                'northern-ireland': 'ireland'
                            }
                            
                            country_name = country_map.get(source_class, source_class)
                            
                            # Aggregate by country if multiple interconnectors
                            if country_name in interconnectors['flows']:
                                interconnectors['flows'][country_name]['capacity'] += power
                                interconnectors['flows'][country_name]['percentage'] += percentage
                            else:
                                interconnectors['flows'][country_name] = {
                                    'capacity': power,
                                    'percentage': percentage,
                                    'direction': 'import' if power > 0 else 'export'
                                }
                            
                            # Update totals
                            if power > 0:
                                interconnectors['total_imports'] += power
                            else:
                                interconnectors['total_exports'] += abs(power)
                            
                            logger.info(f"Extracted interconnector {source_class}: {power} GW ({percentage}%)")
        
        # Calculate net position
        interconnectors['net_position'] = interconnectors['total_imports'] - interconnectors['total_exports']
        
        # Round values for cleaner output
        interconnectors['total_imports'] = round(interconnectors['total_imports'], 2)
        interconnectors['total_exports'] = round(interconnectors['total_exports'], 2)
        interconnectors['net_position'] = round(interconnectors['net_position'], 2)
        
        for country in interconnectors['flows']:
            interconnectors['flows'][country]['capacity'] = round(interconnectors['flows'][country]['capacity'], 2)
            interconnectors['flows'][country]['percentage'] = round(interconnectors['flows'][country]['percentage'], 1)
            
    except Exception as e:
        logger.error(f"Error extracting interconnector data: {e}")
    
    return interconnectors