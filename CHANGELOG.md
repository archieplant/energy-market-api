# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.0.0] - 2025-09-11

### 🚀 Major Enhancements

#### Grid Data (BMRS)
- **Individual Energy Sources**: Now provides detailed breakdown of all generation sources
  - Fossil fuels: Gas, coal, oil with exact capacities and percentages
  - Renewables: Wind, solar, hydro with individual metrics
  - Other: Nuclear, biomass with capacity tracking
  - Storage: Pumped hydro and battery storage systems
- **Interconnector Flows**: Real-time import/export data by country (France, Belgium, Netherlands, Ireland, Norway, Denmark)
- **Enhanced Totals**: Comprehensive aggregation with renewable percentage calculations

#### Gas Storage Data
- **Percentage Change Tracking**: Historical comparison data
  - Daily changes (vs yesterday)
  - Weekly changes (vs 7 days ago)  
  - Monthly changes (vs 30 days ago)
- **Enhanced EU Data**: EU aggregated storage with trend analysis
- **Improved UK Data**: UK Post-Brexit storage levels with change tracking
- **Risk Assessment**: Dynamic risk level calculation based on storage levels

#### N2EX Pricing
- **Day-Ahead Forecasting**: Tomorrow's electricity prices and market forecasts
- **Volatility Metrics**: Price change analysis and trend identification
- **Enhanced Data Sources**: Improved reliability with APXMIDP as primary source
- **Settlement Period Details**: Granular pricing data for market analysis
- **Negative Price Handling**: Proper handling of renewable over-generation periods

#### Weather Data (Manchester Focus)
- **Location Optimization**: Focused on Manchester, UK for central coverage
- **Detailed Wind Analysis**: 
  - Today's high, low, and average wind speeds
  - Hourly wind data for renewable correlation
  - Wind variability and strength analysis
- **7-Day Forecast**: Complete weekly outlook with:
  - Daily temperature ranges
  - Wind speed forecasts
  - Weather condition summaries
- **Seasonal Comparisons**: Temperature and conditions vs historical averages
- **Energy Correlations**: Pre-analyzed indicators for:
  - Renewable generation potential
  - Wind forecast reliability
  - Heating demand indicators

### 🔧 Technical Improvements
- **Enhanced Error Handling**: Better graceful degradation for individual data sources
- **Improved Data Structure**: Optimized JSON responses for AI analysis
- **Performance Optimizations**: More efficient data processing and caching
- **Test Organization**: Moved tests to dedicated `/tests` directory

### 📊 API Response Changes
- **Breaking Changes**: Response structure significantly enhanced with new fields
- **Backward Compatibility**: Consider upgrading integrations to use new data fields
- **New Data Fields**: 
  - Individual energy source capacities
  - Interconnector flows by country
  - Gas storage percentage changes
  - Weather energy correlations
  - Price volatility metrics

## [1.0.0] - 2025-09-10

### Added
- Initial release with basic energy market data collection
- Flask web service with CORS support
- Grid data scraping from grid.iamkate.com
- Gas storage data from AGSI+ API
- Weather data from WeatherAPI.com
- N2EX pricing from Elexon BMRS API
- Combined market data endpoint
- Railway deployment configuration
- Basic error handling and logging
- Environment-based configuration