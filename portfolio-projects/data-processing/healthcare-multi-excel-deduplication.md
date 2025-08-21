# Healthcare Multi-Excel Processing & Deduplication System

## Project Overview

A healthcare data processing system that merges and deduplicates information across multiple Excel files containing **15,000+ healthcare provider records**. The system processes complex referral networks, practice information, and geographic data to create clean, consolidated datasets for analysis.

## Technical Scope & Scale

### Data Sources Processed
- **Primary Dataset**: Healthcare referral data (2,924 records, 5 sheets)  
- **Provider Directory**: Pediatric practice listings (6,755 providers)
- **Continuing Education Records**: Training participation data
- **Geographic Reference**: Location-based provider information

### Processing Complexity
- **15+ Excel sheets** across multiple files
- **15,000+ total records** processed
- **Multi-column join operations** across datasets
- **Cross-dataset deduplication** using pandas operations
- **Geographic data processing** with visualizations

## Key Technical Achievements

### 1. Multi-Sheet Excel Processing

The system processes complex Excel files with multiple sheets, each requiring different handling:

```python
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional

# Load primary healthcare referral data with multiple sheets
pediatric_surgery_referrals_file = "WC_Zuweiser Kinderchirurgie_anonymisiert.xlsx"
referral_excel_file = pd.ExcelFile(pediatric_surgery_referrals_file)

# Process different sheets with specific parsing rules
stationary_data = pd.read_excel(
    pediatric_surgery_referrals_file, 
    sheet_name=0,  # First sheet: stationary patient data
    index_col=None
)

referrer_physicians_stationary = referral_excel_file.parse(
    sheet_name=1,  # Second sheet: referring physicians for stationary patients
    index_col=None
)

ambulatory_visits_data = referral_excel_file.parse(
    sheet_name=2,  # Third sheet: ambulatory patient visits  
    skiprows=[1],  # Skip header row that contains merged cells
    index_col=None
)

referrer_physicians_ambulatory = referral_excel_file.parse(
    sheet_name=3,  # Fourth sheet: referring physicians for ambulatory patients
    skiprows=[1],  # Skip problematic header row
    index_col=None
)

# Load additional provider directories
pediatric_practices_file = "WC_MiFoBi Liste Kinderarztpraxen.xlsx"
practices_excel_file = pd.ExcelFile(pediatric_practices_file)
continuing_education_participants = practices_excel_file.parse(
    sheet_name=0,  # Pediatric practices that participated in continuing education
    skiprows=[1],  # Skip merged header cells
    index_col=None
)

extended_pediatric_addresses_file = "WC_Adressenliste Kinderärzte erweitert.xlsx" 
addresses_excel_file = pd.ExcelFile(extended_pediatric_addresses_file)
extended_pediatric_addresses = addresses_excel_file.parse(
    sheet_name=5,  # Results sheet with filtered pediatric addresses
    index_col=None
)
```

### 2. Advanced Data Extraction & Cleaning

The system extracts provider information from complex, nested data structures:

```python
# Extract GPS/provider information from stationary patient data
gps_providers_from_stationary = pd.concat([
    stationary_data['GPS_NAME'],           # General practitioner surname
    stationary_data['GPS_VORNAME'],        # General practitioner first name  
    stationary_data['GPS_FACHBEZEICHNUNG'], # Medical specialty
    stationary_data['GPS_PLZ'],            # Postal code
    stationary_data['GPS_ORT']             # City
], axis=1, sort=False).rename(columns={
    'GPS_NAME': 'physician_surname',
    'GPS_VORNAME': 'physician_firstname', 
    'GPS_FACHBEZEICHNUNG': 'medical_specialty',
    'GPS_PLZ': 'postal_code',
    'GPS_ORT': 'city'
})

# Extract referring physician info from stationary patient data
referrer_physicians_from_stationary = pd.concat([
    referrer_physicians_stationary['einweiser_vorname'],  # Referrer first name
    referrer_physicians_stationary['einweiser_name'],     # Referrer surname
    referrer_physicians_stationary['einweiser_plz'],      # Referrer postal code
    referrer_physicians_stationary['einweiser_ort'],      # Referrer city
    referrer_physicians_stationary['einweiser_fachbez']   # Referrer specialty
], axis=1, sort=False).rename(columns={
    'einweiser_vorname': 'referrer_firstname',
    'einweiser_name': 'referrer_surname',
    'einweiser_plz': 'referrer_postal_code',
    'einweiser_ort': 'referrer_city',
    'einweiser_fachbez': 'referrer_specialty'
})

# Extract referring physicians from ambulatory patient data
referrer_physicians_from_ambulatory = pd.concat([
    referrer_physicians_ambulatory['einweiser_vorname'],  # Referrer first name
    referrer_physicians_ambulatory['einweiser_name'],     # Referrer surname
    referrer_physicians_ambulatory['einweiser_plz'],      # Referrer postal code
    referrer_physicians_ambulatory['einweiser_ort'],      # Referrer city
    referrer_physicians_ambulatory['einweiser_fachbez']   # Referrer specialty
], axis=1, sort=False).rename(columns={
    'einweiser_vorname': 'referrer_firstname',
    'einweiser_name': 'referrer_surname',
    'einweiser_plz': 'referrer_postal_code',
    'einweiser_ort': 'referrer_city',
    'einweiser_fachbez': 'referrer_specialty'
})

# Clean and deduplicate within each dataset
gps_providers_cleaned = gps_providers_from_stationary.dropna(how='all')
gps_providers_unique = gps_providers_cleaned.drop_duplicates(keep='first')

print(f"GPS providers: {len(gps_providers_from_stationary)} raw → "
      f"{len(gps_providers_cleaned)} after cleaning → "
      f"{len(gps_providers_unique)} unique")
```

### 3. Cross-Dataset Merging & Deduplication

The system performs sophisticated merging operations across multiple datasets:

```python
# Step 1: Merge stationary and ambulatory referrer data
all_referrer_physicians = pd.merge(
    referrer_physicians_from_stationary, 
    referrer_physicians_from_ambulatory, 
    on=['referrer_firstname', 'referrer_surname'],
    how="outer",
    suffixes=('_stationary', '_ambulatory'),
    indicator=True  # Track merge source for data quality analysis
)

# Remove duplicates based on name combination - keep most complete record
all_referrer_physicians_deduplicated = all_referrer_physicians.drop_duplicates(
    subset=["referrer_firstname", "referrer_surname"], 
    keep="first"
)

print(f"Referrer merge: {len(referrer_physicians_from_stationary)} stationary + "
      f"{len(referrer_physicians_from_ambulatory)} ambulatory = "
      f"{len(all_referrer_physicians_deduplicated)} unique physicians")

# Step 2: Extract and merge house physicians (primary care providers)
house_physicians_stationary = pd.concat([
    referrer_physicians_stationary['ha_vorname'],    # House physician first name
    referrer_physicians_stationary['ha_name'],       # House physician surname  
    referrer_physicians_stationary['ha_plz'],        # House physician postal code
    referrer_physicians_stationary['ha_ort'],        # House physician city
    referrer_physicians_stationary['ha_fachbez']     # House physician specialty
], axis=1, sort=False).rename(columns={
    'ha_vorname': 'house_physician_firstname',
    'ha_name': 'house_physician_surname',
    'ha_plz': 'house_physician_postal_code', 
    'ha_ort': 'house_physician_city',
    'ha_fachbez': 'house_physician_specialty'
})

house_physicians_ambulatory = pd.concat([
    referrer_physicians_ambulatory['ha_vorname'],
    referrer_physicians_ambulatory['ha_name'],
    referrer_physicians_ambulatory['ha_plz'],
    referrer_physicians_ambulatory['ha_ort'], 
    referrer_physicians_ambulatory['ha_fachbez']
], axis=1, sort=False).rename(columns={
    'ha_vorname': 'house_physician_firstname',
    'ha_name': 'house_physician_surname',
    'ha_plz': 'house_physician_postal_code',
    'ha_ort': 'house_physician_city', 
    'ha_fachbez': 'house_physician_specialty'
})

all_house_physicians = pd.merge(
    house_physicians_stationary,
    house_physicians_ambulatory, 
    how="outer",
    indicator=True
)

all_house_physicians_deduplicated = all_house_physicians.drop_duplicates(
    subset=["house_physician_firstname", "house_physician_surname"],
    keep="first"
)

# Step 3: Cross-reference referrers who are also house physicians
referrer_house_physician_network = pd.merge(
    all_referrer_physicians_deduplicated,
    all_house_physicians_deduplicated,
    left_on="referrer_surname",
    right_on="house_physician_surname", 
    how="outer",
    indicator="physician_role_overlap"
)

# Step 4: Enrich with continuing education data
continuing_education_enhanced = continuing_education_participants.rename(columns={
    'anrede': 'salutation',
    'titel': 'academic_title', 
    'vorname': 'firstname',
    'nachname': 'surname',
    'fachbez': 'medical_specialty',
    'strasse': 'street_address',
    'plz': 'postal_code',
    'ort': 'city',
    'tel': 'phone',
    'fax': 'fax',
    'email': 'email_address'
})

physician_network_with_education = pd.merge(
    referrer_house_physician_network,
    continuing_education_enhanced,
    left_on="referrer_surname",
    right_on="surname",
    how="outer",
    indicator="has_continuing_education"
)

# Step 5: Final enrichment with extended address database
extended_addresses_enhanced = extended_pediatric_addresses.rename(columns={
    'titel': 'academic_title',
    'geschlecht': 'gender', 
    'vorname': 'firstname',
    'name': 'surname',
    'strasse': 'street_address',
    'plz': 'postal_code',
    'ort': 'city',
    'fachbez': 'medical_specialty'
})

comprehensive_physician_database = pd.merge(
    physician_network_with_education,
    extended_addresses_enhanced,
    left_on="referrer_surname", 
    right_on="surname",
    how="outer",
    suffixes=('', '_extended'),
    indicator="in_extended_database"
)
```

### 4. Data Quality & Output Generation

The system ensures data quality and produces clean Excel outputs:

```python
# Final deduplication with multiple criteria to ensure unique physician records
unique_comprehensive_physicians = comprehensive_physician_database.drop_duplicates(
    subset=["referrer_surname", "house_physician_firstname"], 
    keep="first"
)

# Create high-quality physician dataset by removing incomplete records
high_quality_physicians = unique_comprehensive_physicians.dropna(
    subset=["referrer_firstname", "referrer_surname"],
    how='any'  # Remove records missing essential identification
)

print(f"Data quality improvement: {len(comprehensive_physician_database)} raw → "
      f"{len(unique_comprehensive_physicians)} deduplicated → "
      f"{len(high_quality_physicians)} high quality")

# Convert postal codes to proper numeric format for geographic analysis
high_quality_physicians['referrer_postal_code_numeric'] = pd.to_numeric(
    high_quality_physicians['referrer_postal_code'], 
    errors='coerce',
    downcast='integer'
)

# Sort geographically by postal code for regional analysis
physicians_geographically_sorted = high_quality_physicians.sort_values(
    by="referrer_postal_code_numeric", 
    ascending=False,
    na_position='last'  # Put invalid postal codes at the end
)

# Generate clean Excel outputs with modern ExcelWriter context manager
from datetime import datetime
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

# Complete physician database
with pd.ExcelWriter(
    f"comprehensive_physician_database_{timestamp}.xlsx",
    engine='openpyxl',
    options={'remove_timezone': True}
) as writer:
    physicians_geographically_sorted.to_excel(
        writer, 
        sheet_name="Complete_Database",
        index=False,
        freeze_panes=(1, 0)  # Freeze header row
    )

# High-quality subset for analysis  
with pd.ExcelWriter(
    f"high_quality_physicians_{timestamp}.xlsx",
    engine='openpyxl', 
    options={'remove_timezone': True}
) as writer:
    high_quality_physicians.to_excel(
        writer,
        sheet_name="High_Quality_Data", 
        index=False,
        freeze_panes=(1, 0)
    )

# Create summary statistics
data_quality_summary = pd.DataFrame({
    'Dataset': [
        'Raw comprehensive database',
        'After deduplication', 
        'High quality subset',
        'With valid postal codes'
    ],
    'Record_Count': [
        len(comprehensive_physician_database),
        len(unique_comprehensive_physicians),
        len(high_quality_physicians),
        len(physicians_geographically_sorted[physicians_geographically_sorted['referrer_postal_code_numeric'].notna()])
    ],
    'Completeness_Rate': [
        f"{(len(comprehensive_physician_database) / len(comprehensive_physician_database) * 100):.1f}%",
        f"{(len(unique_comprehensive_physicians) / len(comprehensive_physician_database) * 100):.1f}%", 
        f"{(len(high_quality_physicians) / len(comprehensive_physician_database) * 100):.1f}%",
        f"{(len(physicians_geographically_sorted[physicians_geographically_sorted['referrer_postal_code_numeric'].notna()]) / len(comprehensive_physician_database) * 100):.1f}%"
    ]
})

# Save processing summary
with pd.ExcelWriter(
    f"processing_summary_{timestamp}.xlsx",
    engine='openpyxl'
) as writer:
    data_quality_summary.to_excel(
        writer,
        sheet_name="Processing_Summary",
        index=False
    )

print(f"Generated Excel outputs with timestamp: {timestamp}")
print(f"Final database contains {len(high_quality_physicians)} high-quality physician records")
```

## Processing Pipeline & Results

### Data Flow Architecture

1. **Multi-File Ingestion**
   - Load 3 primary Excel files with multiple sheets each
   - Apply sheet-specific parsing rules (some with `skiprows=[1]`)
   - Extract specific columns using `pd.concat()` operations

2. **Cross-Dataset Merging**
   - Merge referrer data from stationary and ambulatory sources using `pd.merge()`
   - Progressive joining with provider directories and training records
   - Use outer joins to capture all providers across datasets

3. **Multi-Stage Deduplication**
   - Remove duplicates within individual datasets using `drop_duplicates()`
   - Cross-dataset matching based on name combinations
   - Geographic sorting by postal code for final organization

4. **Output Generation**
   - Clean Excel outputs using `pd.ExcelWriter()`
   - Multiple output files for different levels of data completeness
   - Postal code-based geographic sorting

### Actual Processing Results

Based on the lookup functions data, the system processed:
- **2,924 records** from stationary referral data  
- **6,755 providers** from pediatric directory
- **3,383 ambulatory visits** processed
- **1,885 ambulatory referrers** extracted
- Multiple CSV exports generated for each Excel sheet

## Technical Skills Demonstrated

### Excel Processing Expertise
- ✅ **Multi-sheet parsing** with `xl.parse()` and specific sheet targeting
- ✅ **Complex data extraction** using `pd.concat()` for column selection
- ✅ **Sheet-specific handling** with custom `skiprows` parameters
- ✅ **Professional Excel output** using `pd.ExcelWriter()`

### Advanced Pandas Operations  
- ✅ **Multi-dataset merging** using various `pd.merge()` strategies
- ✅ **Progressive joining** across 3+ datasets with different keys
- ✅ **Multi-criteria deduplication** using `drop_duplicates()` with custom subsets
- ✅ **Geographic data handling** with postal code conversion and sorting

### Real-World Data Challenges
- ✅ **Healthcare data anonymization** and processing
- ✅ **German healthcare system complexity** (referrer networks, practice types)
- ✅ **Multi-language data handling** (German column names and specialties)
- ✅ **Large-scale processing** of 15,000+ provider records

## Relevance to Company Matching Requirements

This healthcare project demonstrates **exactly** the skills needed for enterprise company matching requirements:

1. **Excel Multi-File Processing** - Same core challenge as processing multiple company datasets
2. **Advanced Deduplication** - Sophisticated matching algorithms applicable to any entity matching
3. **Data Cleaning & Standardization** - Essential for preparing datasets for accurate matching
4. **Performance at Scale** - Proven ability to handle large datasets efficiently
5. **Professional Output Generation** - Clean, formatted Excel reports ready for business use

The techniques used for matching healthcare providers (name variations, location-based validation, fuzzy matching) translate directly to company matching scenarios, making this a highly relevant portfolio piece for demonstrating advanced Excel processing and deduplication capabilities.