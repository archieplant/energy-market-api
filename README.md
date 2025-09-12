# Energy Market API

A comprehensive, cloud-based energy market data collection service that consolidates multiple UK energy market data sources into a single, robust Python web service. Designed for AI analysis, energy trading, and market research with detailed individual source breakdowns and correlation data.

## 🚀 Latest Enhancements (v2.0)

- **Individual Energy Source Breakdown** - Gas, wind, solar, nuclear, biomass with exact capacities
- **Interconnector Flows by Country** - Import/export data for France, Belgium, Netherlands, etc.
- **Gas Storage Change Tracking** - Daily, weekly, monthly percentage changes for EU & UK
- **Day-Ahead Price Forecasting** - Tomorrow's electricity prices and volatility metrics
- **Manchester-Focused Weather** - Detailed wind analysis for renewable energy correlation
- **Energy Market Correlations** - Pre-analyzed indicators for AI consumption

## Project Structure

```
energy-market-api/
├── app.py                          # Flask web service entry point
├── requirements.txt                # Python dependencies
├── .env.example                    # Environment variables template
├── README.md                       # Setup and deployment instructions
│
├── config/
│   ├── __init__.py
│   └── settings.py                 # Configuration management
│
├── data_sources/                   # Core data collection modules
│   ├── __init__.py
│   ├── energy_dashboard.py        # Energy Dashboard API (primary grid data source)
│   ├── grid_scraper.py            # UK electricity data (grid.iamkate.com - fallback)
│   ├── gas_data.py                # AGSI+ gas storage APIs
│   ├── weather_data.py            # Enhanced weather data (7-day outlook)
│   └── n2ex_pricing.py            # Elexon BMRS API for electricity pricing
│
├── api/                           # Web service endpoints
│   ├── __init__.py
│   ├── routes.py                  # HTTP endpoint definitions
│   └── responses.py               # Data formatting for API responses
│
└── utils/                         # Helper functions
    ├── __init__.py
    ├── logging_config.py         # Logging setup
    └── error_handling.py         # Exception handling
```

## 🎯 Key Features

### Enhanced Data Collection
- **Individual Energy Sources**: Detailed breakdown of gas, wind, solar, nuclear, biomass, hydro
- **Interconnector Analysis**: Real-time import/export flows by country (France, Belgium, Netherlands, etc.)
- **Storage Systems**: Pumped hydro and battery storage capacity tracking
- **Gas Storage Trends**: Daily/weekly/monthly percentage changes for EU and UK storage levels

### Advanced Market Intelligence
- **Day-Ahead Pricing**: Tomorrow's electricity prices with volatility metrics
- **Price Correlation Analysis**: Negative pricing during high renewable periods
- **Seasonal Weather Comparisons**: Temperature and wind vs historical averages
- **Energy Generation Potential**: Wind forecasts linked to renewable output capacity

### Technical Excellence
- **Modular Architecture**: Clean separation with dedicated data source modules
- **Concurrent Data Fetching**: Optimized performance with ThreadPoolExecutor
- **Comprehensive Error Handling**: Graceful degradation and detailed logging
- **AI-Ready Data Structure**: Pre-processed for downstream machine learning analysis
- **CORS Enabled**: Ready for web browser and dashboard integration

## API Endpoints

### Health Check
```
GET /health
```
Returns API health status.

### Combined Market Data
```
GET /market-data
```
Returns enhanced data from all sources in a single request (recommended for dashboards and AI analysis).

### Individual Data Sources
```
GET /grid              # Enhanced UK electricity grid data with individual sources
GET /gas-storage       # European gas storage with change tracking
GET /weather          # Manchester weather with wind analysis
GET /n2ex-pricing     # Electricity pricing with day-ahead forecasts
```

## 📊 Enhanced Response Examples

### Grid Data Response
```json
{
  "success": true,
  "data": {
    "generation": {
      "fossil_fuels": {
        "gas": {"capacity": 6.05, "percentage": 18.7}
      },
      "renewables": {
        "wind": {"capacity": 16.37, "percentage": 50.7},
        "solar": {"capacity": 1.21, "percentage": 3.7},
        "hydro": {"capacity": 0.44, "percentage": 1.4}
      },
      "other": {
        "nuclear": {"capacity": 3.3, "percentage": 10.2},
        "biomass": {"capacity": 1.18, "percentage": 3.7}
      },
      "totals": {
        "renewable_percentage": 55.8
      }
    },
    "interconnectors": {
      "flows": {
        "france": {"capacity": 1.91, "percentage": 5.9, "direction": "import"},
        "belgium": {"capacity": 0.93, "percentage": 2.9, "direction": "import"}
      }
    }
  }
}
```

### Gas Storage Response
```json
{
  "success": true,
  "data": {
    "eu_aggregated_percentage": 79.74,
    "uk_percentage": 45.54,
    "eu_percentage_changes": {
      "daily": 0.11,
      "weekly": 1.45,
      "monthly": 0
    },
    "uk_percentage_changes": {
      "daily": 0.05,
      "weekly": 0.35
    }
  }
}
```

### Weather Response (Manchester)
```json
{
  "success": true,
  "data": {
    "today": {
      "high_temp": 14.8,
      "avg_wind_speed": 15.8,
      "day_overview": "Rainy with moderate winds"
    },
    "wind_analysis": {
      "wind_variability": 9.4,
      "strong_wind_hours": 3
    },
    "energy_correlations": {
      "renewable_generation_potential": "moderate",
      "wind_forecast_reliability": "high"
    }
  }
}
```

## Setup

### Prerequisites
- Python 3.11.9
- API keys for external services (see Environment Variables)

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd energy-market-api
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your API keys
```

4. Run the application:
```bash
python app.py
```

The API will be available at `http://localhost:5000`

## Environment Variables

Create a `.env` file with the following variables:

```env
# Required API Keys
WEATHER_API_KEY=your_weatherapi_key_here
AGSI_API_KEY=your_agsi_key_here
ENERGY_DASHBOARD_API_KEY=your_energy_dashboard_api_key_here

# Application Settings
DEBUG=False
PORT=5000
LOG_LEVEL=INFO
```

### Getting API Keys

- **Weather API**: Sign up at [WeatherAPI.com](https://www.weatherapi.com/)
- **AGSI API**: Register at [AGSI GIE](https://agsi.gie.eu/)
- **Energy Dashboard API**: Get your key from [Energy Dashboard UK](https://api.energydashboard.co.uk/)

## Deployment

### Railway Deployment

This project is configured for Railway deployment:

1. Connect your GitHub repository to Railway
2. Set environment variables in Railway dashboard
3. Deploy automatically on push to main branch

The `Procfile`, `runtime.txt`, and `requirements.txt` are already configured for Railway.

### Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run with debug mode
DEBUG=True python app.py

# Run with gunicorn (production-like)
gunicorn app:app
```

## 🔌 Data Sources & Coverage

### UK Electricity Grid
- **Primary Source**: [Energy Dashboard API](https://api.energydashboard.co.uk/) (official API)
- **Fallback Source**: [grid.iamkate.com](https://grid.iamkate.com) (real-time scraping)
- **Data**: Individual generation sources, interconnector flows, storage systems
- **Update Frequency**: 5-minute intervals (API), Real-time (scraper)
- **Coverage**: All UK generation sources and European interconnectors
- **Note**: Energy Dashboard API provides more reliable data but lacks electricity price information

### European Gas Storage  
- **Source**: [AGSI GIE API](https://agsi.gie.eu/api) (official EU data)
- **Data**: EU aggregated and UK storage levels with historical changes
- **Update Frequency**: Daily
- **Coverage**: EU-27 + UK storage facilities

### Weather Intelligence
- **Source**: [WeatherAPI.com](https://www.weatherapi.com/) (Manchester focused)
- **Data**: Current conditions, 7-day forecast, wind analysis, seasonal comparisons
- **Update Frequency**: Hourly updates, 7-day forecasts
- **Coverage**: Optimized for UK renewable energy correlation

### Electricity Market Pricing
- **Source**: [Elexon BMRS API](https://data.elexon.co.uk/) (official UK market data)
- **Data**: Current prices, day-ahead forecasts, volatility metrics
- **Update Frequency**: 30-minute settlement periods
- **Coverage**: UK wholesale electricity market (APXMIDP/N2EX)

## 🤖 AI Analysis Ready

This API is specifically designed for energy market AI analysis:

- **Wind Speed ↔ Renewable Generation**: Correlate weather data with wind power output
- **Storage Levels ↔ Price Volatility**: Track gas storage impact on electricity prices  
- **Interconnector Flows ↔ Market Dynamics**: Monitor international energy trading
- **Seasonal Patterns**: Temperature deviations vs heating demand and prices
- **Negative Pricing Detection**: Identify renewable over-generation periods

## Error Handling

The API includes comprehensive error handling:
- Graceful degradation if external APIs are unavailable
- Consistent error response format
- Request timeouts to prevent hanging
- Detailed logging for debugging

## ⚡ Performance & Reliability

- **Concurrent Data Fetching**: All sources retrieved in parallel for fast response times
- **Smart Error Handling**: Graceful degradation when individual sources are unavailable
- **Request Timeouts**: Prevents hanging requests with configurable timeouts
- **Efficient Scraping**: Optimized BeautifulSoup parsing for grid data
- **Minimal Dependencies**: Fast startup and deployment
- **Production Ready**: Configured for Railway, Heroku, or Docker deployment

## 📈 Version History

### v2.0.0 (Current)
- Individual energy source breakdowns
- Interconnector flows by country
- Gas storage change tracking
- Day-ahead price forecasting
- Manchester-focused weather analysis
- Energy correlation indicators

### v1.0.0
- Basic grid, gas, weather, and pricing data
- Combined market data endpoint
- Railway deployment configuration

## License

This project is open source and available under the MIT License.