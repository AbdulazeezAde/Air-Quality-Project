"""
Respiratory Disease Risk Prediction - Data Collection Pipeline
===============================================================

Collects weather and air quality data for Nigerian state-capital cities using
available API sources. No rows are fabricated when API data is unavailable.

APIs:
1. Open-Meteo (Free, no key required)
2. OpenAQ (API key required; free registration available)
3. OpenWeatherMap (API key optional; historical data usually requires a paid plan)

Dependencies:
    pip install requests pandas numpy python-dotenv
"""

import os
import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import logging

# ============================================================================
# CONFIGURATION
# ============================================================================

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# One city per Nigerian state plus Abuja/FCT.
NIGERIAN_CITIES = {
    "Abia": {"city": "Umuahia", "lat": 5.5320, "lon": 7.4860},
    "Adamawa": {"city": "Yola", "lat": 9.2035, "lon": 12.4954},
    "Akwa Ibom": {"city": "Uyo", "lat": 5.0377, "lon": 7.9128},
    "Anambra": {"city": "Awka", "lat": 6.2101, "lon": 7.0741},
    "Bauchi": {"city": "Bauchi", "lat": 10.3158, "lon": 9.8442},
    "Bayelsa": {"city": "Yenagoa", "lat": 4.9247, "lon": 6.2642},
    "Benue": {"city": "Makurdi", "lat": 7.7322, "lon": 8.5391},
    "Borno": {"city": "Maiduguri", "lat": 11.8311, "lon": 13.1510},
    "Cross River": {"city": "Calabar", "lat": 5.0377, "lon": 8.3431},
    "Delta": {"city": "Asaba", "lat": 6.1985, "lon": 6.7319},
    "Ebonyi": {"city": "Abakaliki", "lat": 6.3249, "lon": 8.1137},
    "Edo": {"city": "Benin City", "lat": 6.3350, "lon": 5.6037},
    "Ekiti": {"city": "Ado Ekiti", "lat": 7.6211, "lon": 5.2215},
    "Enugu": {"city": "Enugu", "lat": 6.4584, "lon": 7.5464},
    "FCT": {"city": "Abuja", "lat": 9.0765, "lon": 7.3986},
    "Gombe": {"city": "Gombe", "lat": 10.2897, "lon": 11.1673},
    "Imo": {"city": "Owerri", "lat": 5.4836, "lon": 7.0333},
    "Jigawa": {"city": "Dutse", "lat": 11.7594, "lon": 9.3392},
    "Kaduna": {"city": "Kaduna", "lat": 10.5105, "lon": 7.4165},
    "Kano": {"city": "Kano", "lat": 12.0022, "lon": 8.5920},
    "Katsina": {"city": "Katsina", "lat": 12.9908, "lon": 7.6018},
    "Kebbi": {"city": "Birnin Kebbi", "lat": 12.4539, "lon": 4.1975},
    "Kogi": {"city": "Lokoja", "lat": 7.8023, "lon": 6.7333},
    "Kwara": {"city": "Ilorin", "lat": 8.4966, "lon": 4.5421},
    "Lagos": {"city": "Ikeja", "lat": 6.6018, "lon": 3.3515},
    "Nasarawa": {"city": "Lafia", "lat": 8.4917, "lon": 8.5167},
    "Niger": {"city": "Minna", "lat": 9.6139, "lon": 6.5569},
    "Ogun": {"city": "Abeokuta", "lat": 7.1475, "lon": 3.3619},
    "Ondo": {"city": "Akure", "lat": 7.2571, "lon": 5.2058},
    "Osun": {"city": "Osogbo", "lat": 7.7827, "lon": 4.5418},
    "Oyo": {"city": "Ibadan", "lat": 7.3775, "lon": 3.9470},
    "Plateau": {"city": "Jos", "lat": 9.8965, "lon": 8.8583},
    "Rivers": {"city": "Port Harcourt", "lat": 4.8156, "lon": 7.0498},
    "Sokoto": {"city": "Sokoto", "lat": 13.0059, "lon": 5.2476},
    "Taraba": {"city": "Jalingo", "lat": 8.8937, "lon": 11.3596},
    "Yobe": {"city": "Damaturu", "lat": 11.7460, "lon": 11.9608},
    "Zamfara": {"city": "Gusau", "lat": 12.1704, "lon": 6.6641},
}

# API Configuration
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "")
OPENAQ_API_KEY = os.getenv("OPENAQ_API_KEY", "")  # Register free at https://explore.openaq.org
DATE_RANGE = 1000  # Days of historical data
OUTPUT_DIR = "data"
OUTPUT_FILE = "raw_comb.csv"

# ============================================================================
# API CLIENTS
# ============================================================================

class RetryableSession:
    """Session with automatic retry logic for network failures"""
    
    @staticmethod
    def get_session():
        session = requests.Session()
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET"]
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        return session


class OpenMeteoAPI:
    """Open-Meteo Weather API (Free, no auth required)"""
    
    BASE_URL = "https://archive-api.open-meteo.com/v1/archive"
    
    @staticmethod
    def fetch_weather(city: str, lat: float, lon: float, days: int = 90) -> Optional[pd.DataFrame]:
        """
        Fetch historical weather data from Open-Meteo
        
        Args:
            city: City name
            lat: Latitude
            lon: Longitude
            days: Number of days of historical data
            
        Returns:
            DataFrame with weather data or None if failed
        """
        try:
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=days)
            
            params = {
                "latitude": lat,
                "longitude": lon,
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m,pressure",
                "timezone": "Africa/Lagos",
            }
            
            session = RetryableSession.get_session()
            response = session.get(OpenMeteoAPI.BASE_URL, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            # Process hourly data
            hourly_data = data.get("hourly", {})
            times = hourly_data.get("time", [])
            temps = hourly_data.get("temperature_2m", [])
            humidity = hourly_data.get("relative_humidity_2m", [])
            wind = hourly_data.get("wind_speed_10m", [])
            pressure = hourly_data.get("pressure", [])
            
            # Aggregate to daily data (take mean of hourly values)
            daily_data = []
            for i in range(0, len(times), 24):
                day_temps = temps[i:i+24]
                day_humidity = humidity[i:i+24]
                day_wind = wind[i:i+24]
                day_pressure = pressure[i:i+24]
                
                if day_temps:  # Ensure we have data
                    daily_data.append({
                        "date": times[i][:10],
                        "temp_c": np.mean(day_temps),
                        "humidity": np.mean(day_humidity),
                        "wind_speed": np.mean(day_wind),
                        "pressure_hpa": np.mean(day_pressure),
                    })
            
            df = pd.DataFrame(daily_data)
            df["city"] = city
            df["lat"] = lat
            df["lon"] = lon
            
            logger.info(f"✓ Open-Meteo: Retrieved {len(df)} records for {city}")
            return df
            
        except Exception as e:
            logger.warning(f"✗ Open-Meteo failed for {city}: {str(e)}")
            return None


class OpenAQAPI:
    """OpenAQ Air Quality API v3 (requires API key — register free at https://explore.openaq.org)"""
    
    BASE_URL = "https://api.openaq.org/v3"
    
    @staticmethod
    def fetch_air_quality(
        city: str,
        lat: float,
        lon: float,
        api_key: str = "",
        days: int = 90
    ) -> Optional[pd.DataFrame]:
        """
        Fetch air quality data from OpenAQ v3.

        Args:
            city: City name
            lat: Latitude
            lon: Longitude
            api_key: OpenAQ API key (register free at https://explore.openaq.org)
            days: Number of days of historical data

        Returns:
            DataFrame with air quality data or None if failed
        """
        if not api_key:
            logger.warning("✗ OpenAQ: API key not provided. Register free at https://explore.openaq.org")
            return None

        try:
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=days)

            headers = {
                "X-API-Key": api_key,
                "Accept": "application/json",
            }

            session = RetryableSession.get_session()

            # Step 1: Find locations near the city (radius 50km)
            locations_response = session.get(
                f"{OpenAQAPI.BASE_URL}/locations",
                headers=headers,
                params={
                    "coordinates": f"{lat},{lon}",
                    "radius": 50000,
                    "limit": 10,
                },
                timeout=10
            )
            locations_response.raise_for_status()
            locations = locations_response.json().get("results", [])

            if not locations:
                logger.warning(f"✗ OpenAQ v3: No monitoring stations found near {city}")
                return None

            location_id = locations[0]["id"]
            logger.debug(f"  OpenAQ: Using station id={location_id} for {city}")

            # Step 2: Fetch sensor measurements for the location
            measurements_response = session.get(
                f"{OpenAQAPI.BASE_URL}/locations/{location_id}/measurements",
                headers=headers,
                params={
                    "date_from": f"{start_date}T00:00:00Z",
                    "date_to": f"{end_date}T23:59:59Z",
                    "limit": 10000,
                },
                timeout=15
            )
            measurements_response.raise_for_status()
            measurements = measurements_response.json().get("results", [])

            if not measurements:
                logger.warning(f"✗ OpenAQ v3: No measurements returned for {city}")
                return None

            # Step 3: Parse and aggregate to daily values per pollutant
            records = []
            for m in measurements:
                parameter = m.get("parameter", {})
                pollutant = parameter.get("name", "").lower() if isinstance(parameter, dict) else str(parameter).lower()
                value = m.get("value")
                period = m.get("period", {})
                timestamp = period.get("datetimeTo", {}).get("local") or period.get("datetimeFrom", {}).get("local")

                if value is not None and timestamp:
                    records.append({
                        "date": pd.to_datetime(timestamp).date(),
                        "pollutant": pollutant,
                        "value": value,
                    })

            if not records:
                logger.warning(f"✗ OpenAQ v3: Could not parse measurements for {city}")
                return None

            raw_df = pd.DataFrame(records)

            # Pivot and aggregate: daily mean per pollutant
            daily_data = []
            for date, group in raw_df.groupby("date"):
                record = {"date": str(date), "city": city, "lat": lat, "lon": lon}
                for pollutant, pgroup in group.groupby("pollutant"):
                    record[pollutant] = pgroup["value"].mean()
                daily_data.append(record)

            result_df = pd.DataFrame(daily_data)
            logger.info(f"✓ OpenAQ v3: Retrieved {len(result_df)} daily records for {city}")
            return result_df

        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 401:
                logger.error("✗ OpenAQ v3: Invalid API key (401 Unauthorized)")
            elif e.response.status_code == 429:
                logger.warning("✗ OpenAQ v3: Rate limit exceeded (429). Slow down requests.")
            else:
                logger.warning(f"✗ OpenAQ v3 HTTP error for {city}: {str(e)}")
            return None
        except Exception as e:
            logger.warning(f"✗ OpenAQ v3 failed for {city}: {str(e)}")
            return None


class OpenWeatherMapAPI:
    """OpenWeatherMap API (Requires API key)"""
    
    BASE_URL = "https://api.openweathermap.org"
    
    @staticmethod
    def fetch_weather(
        city: str,
        lat: float,
        lon: float,
        api_key: str = OPENWEATHER_API_KEY,
        days: int = 90
    ) -> Optional[pd.DataFrame]:
        """
        Fetch historical weather data from OpenWeatherMap (requires API key)
        
        Args:
            city: City name
            lat: Latitude
            lon: Longitude
            api_key: OpenWeatherMap API key
            days: Number of days of historical data
            
        Returns:
            DataFrame with weather data or None if failed
        """
        if not api_key:
            logger.debug("OpenWeatherMap API key not provided, skipping")
            return None
        
        try:
            # OpenWeatherMap historical API requires paid plan
            # Historical weather API requires a paid plan; this source returns no rows unless real data is accessible
            logger.info(f"⊙ OpenWeatherMap: Historical API requires paid plan for {city}")
            return None
            
        except Exception as e:
            logger.warning(f"✗ OpenWeatherMap failed for {city}: {str(e)}")
            return None


class AQICalculator:
    """Calculates AQI from pollutant concentrations"""
    
    # AQI breakpoints (simplified EPA standards)
    AQI_RANGES = {
        "Good": (0, 50),
        "Moderate": (51, 100),
        "Unhealthy for Sensitive": (101, 150),
        "Unhealthy": (151, 200),
        "Very Unhealthy": (201, 300),
        "Hazardous": (301, 500),
    }
    
    PM25_BREAKPOINTS = [12, 35.4, 55.4, 150.4, 250.4, 500.4]
    PM25_AQI_BREAKPOINTS = [50, 100, 150, 200, 300, 500]
    
    @staticmethod
    def calculate_aqi(pm25: float) -> float:
        """Calculate AQI from PM2.5 concentration"""
        if pd.isna(pm25) or pm25 < 0:
            return np.nan
        
        for i, bp in enumerate(AQICalculator.PM25_BREAKPOINTS):
            if pm25 <= bp:
                bp_low = AQICalculator.PM25_BREAKPOINTS[i-1] if i > 0 else 0
                aqi_low = AQICalculator.PM25_AQI_BREAKPOINTS[i-1] if i > 0 else 0
                aqi_high = AQICalculator.PM25_AQI_BREAKPOINTS[i]
                
                aqi = aqi_low + (pm25 - bp_low) * (aqi_high - aqi_low) / (bp - bp_low)
                return max(0, min(500, aqi))
        
        return 500


# ============================================================================
# DATA PROCESSING
# ============================================================================

def get_season(month: int) -> str:
    """Determine season from month (Nigerian calendar)"""
    if month in [12, 1, 2, 3]:  # Dec-Mar: Dry season (Harmattan)
        return "dry"
    else:  # Apr-Nov: Wet season
        return "wet"


def merge_weather_and_air_quality(
    weather_dfs: Dict[str, Optional[pd.DataFrame]],
    air_quality_df: Optional[pd.DataFrame],
    state: str,
    city: str,
    lat: float,
    lon: float
) -> Optional[pd.DataFrame]:
    """
    Merge weather and air quality data.
    Returns None if required real API data is missing.
    """
    available_weather = {
        source: df for source, df in weather_dfs.items()
        if df is not None and not df.empty
    }

    if not available_weather:
        logger.warning(f"Missing weather data for {city}")
        return None

    if air_quality_df is None or air_quality_df.empty:
        logger.warning(f"Missing air quality data for {city}")
        return None

    weather_df = pd.concat(available_weather.values(), ignore_index=True)
    weather_df = (
        weather_df
        .sort_values("date")
        .drop_duplicates(subset=["date", "city"], keep="first")
        .reset_index(drop=True)
    )

    weather_df["date"] = pd.to_datetime(weather_df["date"]).dt.date
    air_quality_df["date"] = pd.to_datetime(air_quality_df["date"]).dt.date

    air_quality_df = air_quality_df.rename(columns={
        "pm2.5": "pm25",
        "pm2_5": "pm25",
    })

    required_pollutants = ["pm25", "pm10", "no2", "so2", "co", "o3"]
    missing = [col for col in required_pollutants if col not in air_quality_df.columns]
    if missing:
        logger.warning(f"Missing pollutant columns for {city}: {', '.join(missing)}")
        return None

    merged_df = weather_df.merge(
        air_quality_df[["date", *required_pollutants]],
        on="date",
        how="inner"
    )

    if merged_df.empty:
        logger.warning(f"No overlapping dates for {city}")
        return None

    merged_df = merged_df.dropna(subset=required_pollutants + ["temp_c", "humidity", "wind_speed", "pressure_hpa"])
    if merged_df.empty:
        logger.warning(f"No complete weather/air-quality rows for {city}")
        return None

    merged_df["state"] = state
    merged_df["city"] = city
    merged_df["lat"] = lat
    merged_df["lon"] = lon

    return merged_df


def calculate_derived_features(df: pd.DataFrame) -> pd.DataFrame:
    """Calculate derived features for the dataset"""
    
    # AQI
    df["aqi"] = df["pm25"].apply(AQICalculator.calculate_aqi)
    df = df.dropna(subset=["aqi"])
    
    # Pollution Load Index (normalized sum of pollutants)
    pollutants = ["pm25", "pm10", "no2", "so2", "co", "o3"]
    normalized = df[pollutants].div(df[pollutants].max(), axis=1)
    df["poll_load_idx"] = normalized.mean(axis=1)
    
    # Temperature-Humidity Index (discomfort index)
    df["temp_hum_idx"] = df["temp_c"] + 0.5 * df["humidity"] / 100 * 35
    
    # Lags for time series features
    df = df.sort_values("date")
    df["pm25_lag1"] = df.groupby("city")["pm25"].shift(1)
    df["pm25_lag2"] = df.groupby("city")["pm25"].shift(2)
    df["aqi_lag1"] = df.groupby("city")["aqi"].shift(1)
    
    # Temporal features
    df["month"] = pd.to_datetime(df["date"]).dt.month
    df["month_sin"] = np.sin(2 * np.pi * df["month"] / 12)
    df["month_cos"] = np.cos(2 * np.pi * df["month"] / 12)
    df["season"] = df["month"].apply(get_season)
    
    # City encoding (dummy)
    city_mapping = {city: i for i, city in enumerate(sorted(df["city"].unique()))}
    df["city_enc"] = df["city"].map(city_mapping)
    
    # AQI Category
    def aqi_category(aqi_val):
        if aqi_val <= 50:
            return 0  # Good
        elif aqi_val <= 100:
            return 1  # Moderate
        elif aqi_val <= 150:
            return 2  # Unhealthy for Sensitive
        elif aqi_val <= 200:
            return 3  # Unhealthy
        else:
            return 4  # Very Unhealthy
    
    df["aqi_cat"] = df["aqi"].apply(aqi_category)
    
    # Risk Label (target variable)
    def calculate_risk(row):
        aqi = row["aqi"]
        pm25 = row["pm25"]
        
        # Simple risk threshold
        if aqi > 150 or pm25 > 75:
            return 2  # High risk
        elif aqi > 100 or pm25 > 50:
            return 1  # Moderate risk
        else:
            return 0  # Low risk
    
    df["risk_label"] = df.apply(calculate_risk, axis=1)
    
    return df


# ============================================================================
# MAIN PIPELINE
# ============================================================================

def collect_data_for_city(state: str, city: str, lat: float, lon: float) -> Optional[pd.DataFrame]:
    """
    Collect weather and air quality data for a city.
    Weather: Open-Meteo and OpenWeatherMap when configured.
    Air quality: OpenAQ v3.
    """
    logger.info(f"\n{'='*60}")
    logger.info(f"Collecting data for {state} / {city} ({lat:.4f}, {lon:.4f})")
    logger.info(f"{'='*60}")

    weather_sources = {
        "open_meteo": None,
        "openweathermap": None,
    }

    logger.info("Fetching weather data from Open-Meteo...")
    weather_sources["open_meteo"] = OpenMeteoAPI.fetch_weather(city, lat, lon, DATE_RANGE)

    logger.info("Fetching weather data from OpenWeatherMap when configured...")
    weather_sources["openweathermap"] = OpenWeatherMapAPI.fetch_weather(city, lat, lon, OPENWEATHER_API_KEY, DATE_RANGE)

    if not any(df is not None and not df.empty for df in weather_sources.values()):
        logger.error(f"All weather sources failed for {city}. Skipping.")
        return None

    logger.info("Fetching air quality data from OpenAQ v3...")
    air_quality_df = OpenAQAPI.fetch_air_quality(city, lat, lon, OPENAQ_API_KEY, DATE_RANGE)

    if air_quality_df is None or air_quality_df.empty:
        logger.error(f"Air quality data unavailable for {city}. Skipping.")
        return None

    logger.info("Merging observed API datasets...")
    merged_df = merge_weather_and_air_quality(weather_sources, air_quality_df, state, city, lat, lon)

    if merged_df is None or merged_df.empty:
        logger.error(f"Merge failed for {city}. Skipping.")
        return None

    merged_df = calculate_derived_features(merged_df)
    logger.info(f"Complete: {len(merged_df)} records for {state} / {city}")
    return merged_df


def main():
    """Main data collection pipeline"""
    
    logger.info("\n" + "="*70)
    logger.info("RESPIRATORY DISEASE RISK PREDICTION - DATA COLLECTION PIPELINE")
    logger.info("="*70)
    logger.info(f"Target cities: {len(NIGERIAN_CITIES)}")
    logger.info(f"Date range: {DATE_RANGE} days")
    logger.info(f"Weather APIs: Open-Meteo, OpenWeatherMap when configured")
    logger.info(f"Air Quality API: OpenAQ v3 (key required)")
    logger.info(f"OpenAQ key set: {'Yes' if OPENAQ_API_KEY else 'No - air quality collection will be skipped'}")
    
    # Create output directory
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Collect data for all cities
    all_data = []
    failed_cities = []
    
    for state, location in NIGERIAN_CITIES.items():
        city = location["city"]
        lat = location["lat"]
        lon = location["lon"]
        try:
            city_data = collect_data_for_city(state, city, lat, lon)
            if city_data is not None:
                all_data.append(city_data)
            else:
                failed_cities.append(city)
        except Exception as e:
            logger.error(f"✗ Unexpected error for {city}: {str(e)}")
            failed_cities.append(city)
    
    if not all_data:
        logger.error("✗ No data collected for any city!")
        return
    
    # Combine all data
    logger.info(f"\n{'='*70}")
    logger.info("COMBINING DATA FROM ALL CITIES")
    logger.info(f"{'='*70}")
    
    df_final = pd.concat(all_data, ignore_index=True)
    df_final = df_final.sort_values(["state", "city", "date"]).reset_index(drop=True)
    
    # Select final columns
    final_columns = [
        "state", "city", "lat", "lon", "date", "month", "season",
        "pm25", "pm10", "no2", "so2", "co", "o3", "aqi",
        "temp_c", "humidity", "wind_speed", "pressure_hpa",
        "poll_load_idx", "temp_hum_idx",
        "pm25_lag1", "pm25_lag2", "aqi_lag1",
        "month_sin", "month_cos", "city_enc", "aqi_cat",
        "risk_label"
    ]
    
    df_final = df_final[final_columns]
    
    # Save
    output_path = os.path.join(OUTPUT_DIR, OUTPUT_FILE)
    df_final.to_csv(output_path, index=False)
    
    logger.info(f"\n✓ Dataset saved: {output_path}")
    logger.info(f"  Shape: {df_final.shape}")
    logger.info(f"  Columns: {len(df_final.columns)}")
    logger.info(f"  Date range: {df_final['date'].min()} to {df_final['date'].max()}")
    logger.info(f"  States/FCT: {df_final['state'].nunique()}")
    logger.info(f"  Cities: {df_final['city'].nunique()}")
    logger.info(f"\n  Risk label distribution:")
    risk_dist = df_final["risk_label"].value_counts().sort_index()
    for risk_level, count in risk_dist.items():
        pct = 100 * count / len(df_final)
        label = ["Low", "Moderate", "High"][risk_level]
        logger.info(f"    {label} ({risk_level}): {count:,} ({pct:.1f}%)")
    
    if failed_cities:
        logger.warning(f"\n⚠ Failed cities ({len(failed_cities)}):")
        for city in failed_cities:
            logger.warning(f"  - {city}")
    
    logger.info(f"\n✓ Data collection complete!")
    
    return df_final


if __name__ == "__main__":
    df = main()
    
    # Display sample
    print("\n" + "="*70)
    print("SAMPLE DATA (first 5 rows)")
    print("="*70)
    if df is not None:
        print(df.head().to_string())
