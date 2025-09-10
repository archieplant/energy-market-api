# Energy Market API

A modular, cloud-based energy market data collection service that consolidates multiple UK energy market data sources into a single, robust Python web service. Designed to replace multiple unreliable API calls with comprehensive, structured market data for n8n workflows and AI analysis.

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
│   ├── grid_scraper.py            # UK electricity data (grid.iamkate.com)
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

## Features

- **Modular Architecture**: Clean separation of concerns with dedicated modules
- **UK Electricity Grid Data**: Real-time generation mix, demand, and renewable percentage
- **European Gas Storage**: Storage levels and trends from AGSI+ API
- **Enhanced Weather Data**: Current conditions and 7-day forecast optimized for energy analysis
- **Electricity Pricing**: N2EX market pricing data from Elexon BMRS API
- **Concurrent Data Fetching**: Optimized performance with ThreadPoolExecutor
- **Comprehensive Error Handling**: Graceful degradation and detailed logging
- **CORS Enabled**: Ready for web browser integration
- **Railway Deployment Ready**: Configured for easy cloud deployment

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
Returns data from all sources in a single request (recommended for dashboards).

### Individual Data Sources
```
GET /grid              # UK electricity grid data
GET /gas-storage       # European gas storage data
GET /weather          # UK weather conditions
GET /n2ex-pricing     # Electricity pricing data
```

## Response Format

All endpoints return consistent JSON responses:

```json
{
  "success": true,
  "data": { /* endpoint-specific data */ },
  "timestamp": "2025-09-10T12:00:00Z"
}
```

Error responses:
```json
{
  "success": false,
  "error": "Error description",
  "timestamp": "2025-09-10T12:00:00Z"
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

# Application Settings
DEBUG=False
PORT=5000
LOG_LEVEL=INFO
```

### Getting API Keys

- **Weather API**: Sign up at [WeatherAPI.com](https://www.weatherapi.com/)
- **AGSI API**: Register at [AGSI GIE](https://agsi.gie.eu/)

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

## Data Sources

- **Grid Data**: [grid.iamkate.com](https://grid.iamkate.com) (web scraping)
- **Gas Storage**: [AGSI GIE API](https://agsi.gie.eu/api)
- **Weather**: [WeatherAPI.com](https://www.weatherapi.com/)
- **Electricity Pricing**: [Elexon BMRS API](https://data.elexon.co.uk/)

## Error Handling

The API includes comprehensive error handling:
- Graceful degradation if external APIs are unavailable
- Consistent error response format
- Request timeouts to prevent hanging
- Detailed logging for debugging

## Performance

- Concurrent data fetching reduces response times
- Request timeouts prevent hanging requests
- Efficient web scraping with BeautifulSoup
- Minimal dependencies for fast startup

## License

This project is open source and available under the MIT License.