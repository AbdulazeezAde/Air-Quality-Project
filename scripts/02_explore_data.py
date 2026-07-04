"""
Quick Start: Loading and Exploring Collected Data
===================================================

Simple script to load the collected dataset and perform basic analysis.

Usage:
    python 02_explore_data.py
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime

# ============================================================================
# CONFIGURATION
# ============================================================================

DATA_FILE = "data/raw_combined.csv"

# ============================================================================
# LOAD DATA
# ============================================================================

def load_dataset(filepath: str = DATA_FILE) -> pd.DataFrame:
    """Load the collected dataset"""
    
    if not os.path.exists(filepath):
        print(f"✗ Data file not found: {filepath}")
        print(f"  Run: python 01_data_collection.py")
        return None
    
    print(f"Loading {filepath}...")
    df = pd.read_csv(filepath)
    
    # Convert date column to datetime
    df['date'] = pd.to_datetime(df['date'])
    
    print(f"✓ Loaded {len(df):,} records")
    
    return df


# ============================================================================
# BASIC EXPLORATION
# ============================================================================

def explore_dataset(df: pd.DataFrame):
    """Perform basic exploration of the dataset"""
    
    print("\n" + "="*70)
    print("DATASET OVERVIEW")
    print("="*70)
    
    # Basic info
    print(f"\nShape: {df.shape[0]:,} rows × {df.shape[1]} columns")
    print(f"Memory usage: {df.memory_usage().sum() / 1024**2:.2f} MB")
    
    # Date range
    print(f"\nDate range: {df['date'].min().date()} to {df['date'].max().date()}")
    print(f"Days covered: {(df['date'].max() - df['date'].min()).days + 1}")
    
    # Cities
    print(f"\nCities: {df['city'].nunique()}")
    for city in sorted(df['city'].unique()):
        count = len(df[df['city'] == city])
        print(f"  - {city}: {count} records")


def show_summary_statistics(df: pd.DataFrame):
    """Show summary statistics"""
    
    print("\n" + "="*70)
    print("SUMMARY STATISTICS")
    print("="*70)
    
    # Pollutants
    pollutants = ['pm25', 'pm10', 'no2', 'so2', 'co', 'o3']
    print("\nAir Quality Pollutants (µg/m³ or ppb)")
    print(df[pollutants].describe().round(2))
    
    # Weather
    weather = ['temp_c', 'humidity', 'wind_speed', 'pressure_hpa']
    print("\nWeather Conditions")
    print(df[weather].describe().round(2))
    
    # AQI and Risk
    print("\nAQI and Risk Metrics")
    print(df[['aqi', 'poll_load_idx', 'temp_hum_idx']].describe().round(2))


def show_risk_distribution(df: pd.DataFrame):
    """Show risk label distribution"""
    
    print("\n" + "="*70)
    print("RISK LABEL DISTRIBUTION")
    print("="*70)
    
    risk_labels = {0: "Low", 1: "Moderate", 2: "High"}
    
    dist = df['risk_label'].value_counts().sort_index()
    total = len(df)
    
    print(f"\nTotal records: {total:,}\n")
    
    for risk_level, count in dist.items():
        pct = 100 * count / total
        label = risk_labels.get(risk_level, "Unknown")
        bar = "█" * int(pct / 2)
        print(f"{label:12} ({risk_level}): {count:6,} ({pct:5.1f}%) {bar}")


def show_missing_values(df: pd.DataFrame):
    """Show missing values"""
    
    print("\n" + "="*70)
    print("DATA QUALITY")
    print("="*70)
    
    missing = df.isnull().sum()
    missing_pct = 100 * missing / len(df)
    
    has_missing = missing[missing > 0]
    
    if len(has_missing) == 0:
        print("\n✓ No missing values detected!")
    else:
        print(f"\nMissing values ({len(has_missing)} columns):")
        for col, count in has_missing.items():
            pct = missing_pct[col]
            print(f"  - {col}: {count} ({pct:.2f}%)")
    
    # Duplicates
    duplicates = df.duplicated().sum()
    if duplicates > 0:
        print(f"\n⚠ Duplicate rows: {duplicates}")
    else:
        print("\n✓ No duplicate rows")


# ============================================================================
# ANALYSIS
# ============================================================================

def analyze_by_city(df: pd.DataFrame):
    """Analyze metrics by city"""
    
    print("\n" + "="*70)
    print("ANALYSIS BY CITY")
    print("="*70)
    
    # Average PM2.5 by city
    print("\nAverage PM2.5 by City (µg/m³):")
    pm25_by_city = df.groupby('city')['pm25'].mean().sort_values(ascending=False)
    for city, pm25 in pm25_by_city.items():
        risk = "HIGH" if pm25 > 75 else "MOD" if pm25 > 50 else "LOW"
        print(f"  {city:20} {pm25:6.1f} [{risk}]")
    
    # Average temperature by city
    print("\nAverage Temperature by City (°C):")
    temp_by_city = df.groupby('city')['temp_c'].mean().sort_values(ascending=False)
    for city, temp in temp_by_city.items():
        print(f"  {city:20} {temp:6.1f}°C")
    
    # Risk distribution by city
    print("\nHigh Risk Days by City:")
    high_risk_by_city = df[df['risk_label'] == 2].groupby('city').size().sort_values(ascending=False)
    for city, count in high_risk_by_city.items():
        pct = 100 * count / len(df[df['city'] == city])
        print(f"  {city:20} {count:4} days ({pct:5.1f}%)")


def analyze_seasonal_patterns(df: pd.DataFrame):
    """Analyze seasonal patterns"""
    
    print("\n" + "="*70)
    print("SEASONAL PATTERNS")
    print("="*70)
    
    # PM2.5 by season
    print("\nAverage PM2.5 by Season (µg/m³):")
    pm25_by_season = df.groupby('season')['pm25'].agg(['mean', 'std', 'min', 'max'])
    print(pm25_by_season.round(2))
    
    # Temperature by season
    print("\nAverage Temperature by Season (°C):")
    temp_by_season = df.groupby('season')['temp_c'].agg(['mean', 'std', 'min', 'max'])
    print(temp_by_season.round(2))
    
    # Humidity by season
    print("\nAverage Humidity by Season (%):")
    hum_by_season = df.groupby('season')['humidity'].agg(['mean', 'std', 'min', 'max'])
    print(hum_by_season.round(2))
    
    # Risk by season
    print("\nRisk Distribution by Season:")
    risk_by_season = pd.crosstab(df['season'], df['risk_label'], normalize='index') * 100
    risk_by_season.columns = ['Low', 'Moderate', 'High']
    print(risk_by_season.round(1))


def analyze_correlations(df: pd.DataFrame):
    """Analyze feature correlations"""
    
    print("\n" + "="*70)
    print("FEATURE CORRELATIONS")
    print("="*70)
    
    # Correlations with risk_label
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    correlations = df[numeric_cols].corr()['risk_label'].sort_values(ascending=False)
    
    print("\nCorrelation with Risk Label:")
    print(correlations[correlations.index != 'risk_label'].round(3))
    
    # Pollutant correlations
    print("\nPollutant Intercorrelations:")
    pollutants = ['pm25', 'pm10', 'no2', 'so2', 'co', 'o3']
    pollutant_corr = df[pollutants].corr()
    print(pollutant_corr.round(3))


# ============================================================================
# SAMPLE RECORDS
# ============================================================================

def show_sample_records(df: pd.DataFrame, n: int = 5):
    """Show sample records"""
    
    print("\n" + "="*70)
    print(f"SAMPLE RECORDS (first {n})")
    print("="*70)
    
    pd.set_option('display.max_columns', None)
    pd.set_option('display.width', None)
    pd.set_option('display.max_colwidth', None)
    
    print(df.head(n).to_string())
    
    print("\n" + "="*70)
    print(f"SAMPLE RECORDS (by risk level)")
    print("="*70)
    
    for risk_level, label in {0: "Low", 1: "Moderate", 2: "High"}.items():
        print(f"\n{label} Risk Example:")
        sample = df[df['risk_label'] == risk_level].head(1)
        if not sample.empty:
            print(sample.to_string())


# ============================================================================
# EXPORT ANALYSIS
# ============================================================================

def export_analysis(df: pd.DataFrame, output_dir: str = "data"):
    """Export analysis results to CSV"""
    
    os.makedirs(output_dir, exist_ok=True)
    
    # Summary by city
    city_summary = df.groupby('city').agg({
        'pm25': ['mean', 'std', 'min', 'max'],
        'aqi': 'mean',
        'temp_c': 'mean',
        'humidity': 'mean',
        'risk_label': lambda x: (x == 2).sum() / len(x) * 100  # % high risk
    }).round(2)
    city_summary.to_csv(f"{output_dir}/city_summary.csv")
    print(f"\n✓ Exported: {output_dir}/city_summary.csv")
    
    # Summary by season
    season_summary = df.groupby('season').agg({
        'pm25': ['mean', 'std'],
        'aqi': 'mean',
        'temp_c': 'mean',
        'humidity': 'mean',
    }).round(2)
    season_summary.to_csv(f"{output_dir}/season_summary.csv")
    print(f"✓ Exported: {output_dir}/season_summary.csv")
    
    # Risk distribution
    risk_dist = df['risk_label'].value_counts().sort_index()
    risk_dist.index = ['Low', 'Moderate', 'High']
    risk_dist.to_csv(f"{output_dir}/risk_distribution.csv")
    print(f"✓ Exported: {output_dir}/risk_distribution.csv")


# ============================================================================
# MAIN
# ============================================================================

def main():
    """Main analysis pipeline"""
    
    print("\n" + "="*70)
    print("DATA EXPLORATION & ANALYSIS")
    print("Respiratory Disease Risk Prediction")
    print("="*70)
    
    # Load data
    df = load_dataset()
    if df is None:
        return
    
    # Basic exploration
    explore_dataset(df)
    
    # Statistics
    show_summary_statistics(df)
    
    # Risk distribution
    show_risk_distribution(df)
    
    # Data quality
    show_missing_values(df)
    
    # Detailed analysis
    analyze_by_city(df)
    analyze_seasonal_patterns(df)
    analyze_correlations(df)
    
    # Sample records
    show_sample_records(df, n=3)
    
    # Export
    export_analysis(df)
    
    # Final message
    
    print("ANALYSIS COMPLETE")
    print("\n Dataset is ready for preprocessing and modeling!")
    print("\n Next steps:")
    print("  1. Review the statistics and patterns above")
    print("  2. Check exported summaries in data/ folder")
    print("  3. Run: python 02_preprocessing.py (when ready)")
    print("  4. Run: python 03_train_evaluate.py (when ready)")
    print()


if __name__ == "__main__":
    main()
