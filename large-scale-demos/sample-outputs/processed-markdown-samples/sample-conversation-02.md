---
conversation_id: "01H8K9M7N3P4Q5R6S7T8U9V0W2"
title: "Company Data Deduplication Strategies"
created_date: "2024-08-16T14:20:15Z"
updated_date: "2024-08-16T15:05:33Z"
message_count: 8
model_used: "claude-3-sonnet"
conversation_tags: ["data-deduplication", "company-matching", "fuzzy-matching", "excel", "automation"]
total_characters: 3245
has_code_blocks: true
---

# Company Data Deduplication Strategies

**Conversation Date:** August 16, 2024  
**Messages:** 8  
**Duration:** 45 minutes

## Summary

Detailed discussion on implementing company deduplication algorithms for Excel datasets. Covers fuzzy string matching, domain-based matching, and confidence scoring for automated company matching workflows.

---

## Messages

### User (14:20:15)
I need to implement company deduplication across multiple Excel files. Companies might have slight name variations like "Microsoft Corp" vs "Microsoft Corporation". What's the best approach?

### Assistant (14:22:30)
For company deduplication with name variations, I recommend a multi-stage fuzzy matching approach. Here's a comprehensive solution:

```python
import pandas as pd
from fuzzywuzzy import fuzz, process
import re
from typing import Dict, List, Tuple
import logging

class CompanyDeduplicator:
    """Advanced company deduplication with fuzzy matching."""
    
    def __init__(self, similarity_threshold: float = 0.85):
        self.similarity_threshold = similarity_threshold
        self.company_suffixes = [
            'inc', 'inc.', 'corp', 'corp.', 'corporation', 
            'llc', 'ltd', 'ltd.', 'company', 'co', 'co.'
        ]
        
    def normalize_company_name(self, name: str) -> str:
        """Normalize company name for better matching."""
        if pd.isna(name):
            return ""
        
        # Convert to lowercase and remove extra whitespace
        normalized = name.lower().strip()
        
        # Remove common suffixes
        for suffix in self.company_suffixes:
            pattern = rf'\b{re.escape(suffix)}\b\.?$'
            normalized = re.sub(pattern, '', normalized).strip()
        
        # Remove special characters and extra spaces
        normalized = re.sub(r'[^\w\s]', '', normalized)
        normalized = re.sub(r'\s+', ' ', normalized)
        
        return normalized
    
    def extract_domain(self, text: str) -> str:
        """Extract domain from URL or email."""
        if pd.isna(text):
            return ""
        
        # Remove protocol and www
        domain = re.sub(r'^https?://', '', str(text).lower())
        domain = re.sub(r'^www\.', '', domain)
        
        # Extract domain part
        if '@' in domain:
            domain = domain.split('@')[-1]
        else:
            domain = domain.split('/')[0]
            
        return domain.strip()
    
    def calculate_match_score(self, company1: Dict, company2: Dict) -> Tuple[float, Dict]:
        """Calculate comprehensive match score between companies."""
        scores = {}
        
        # Name similarity (weighted heavily)
        name1 = self.normalize_company_name(company1.get('name', ''))
        name2 = self.normalize_company_name(company2.get('name', ''))
        
        if name1 and name2:
            scores['name_ratio'] = fuzz.ratio(name1, name2) / 100.0
            scores['name_partial'] = fuzz.partial_ratio(name1, name2) / 100.0
            scores['name_token_sort'] = fuzz.token_sort_ratio(name1, name2) / 100.0
        else:
            scores['name_ratio'] = scores['name_partial'] = scores['name_token_sort'] = 0.0
        
        # Domain matching (exact match gets high score)
        domain1 = self.extract_domain(company1.get('website', ''))
        domain2 = self.extract_domain(company2.get('website', ''))
        
        scores['domain_match'] = 1.0 if domain1 and domain2 and domain1 == domain2 else 0.0
        
        # Calculate weighted final score
        final_score = (
            scores['name_ratio'] * 0.4 +
            scores['name_partial'] * 0.2 +
            scores['name_token_sort'] * 0.2 +
            scores['domain_match'] * 0.2
        )
        
        return final_score, scores
```

### User (14:25:45)
This looks great! How can I apply this to deduplicate across multiple Excel files and generate a clean output?

### Assistant (14:28:20)
Here's a complete pipeline for multi-file company deduplication with Excel output:

```python
class ExcelCompanyDeduplicator:
    """Complete Excel-based company deduplication pipeline."""
    
    def __init__(self, config: Dict):
        self.config = config
        self.deduplicator = CompanyDeduplicator(
            similarity_threshold=config.get('similarity_threshold', 0.85)
        )
        self.all_companies = []
        self.duplicate_groups = []
        
    def load_excel_files(self, file_paths: List[str]) -> pd.DataFrame:
        """Load and combine multiple Excel files."""
        all_data = []
        
        for file_path in file_paths:
            try:
                df = pd.read_excel(file_path)
                df['source_file'] = file_path
                df['original_index'] = df.index
                all_data.append(df)
                logging.info(f"Loaded {len(df)} companies from {file_path}")
            except Exception as e:
                logging.error(f"Failed to load {file_path}: {str(e)}")
        
        combined_df = pd.concat(all_data, ignore_index=True)
        logging.info(f"Total companies loaded: {len(combined_df)}")
        return combined_df
    
    def find_duplicate_groups(self, df: pd.DataFrame) -> List[List[int]]:
        """Find groups of duplicate companies."""
        duplicate_groups = []
        processed_indices = set()
        
        for i, company1 in df.iterrows():
            if i in processed_indices:
                continue
                
            current_group = [i]
            processed_indices.add(i)
            
            company1_data = {
                'name': company1.get('company_name', ''),
                'website': company1.get('website', '')
            }
            
            for j, company2 in df.iterrows():
                if j <= i or j in processed_indices:
                    continue
                
                company2_data = {
                    'name': company2.get('company_name', ''),
                    'website': company2.get('website', '')
                }
                
                score, details = self.deduplicator.calculate_match_score(
                    company1_data, company2_data
                )
                
                if score >= self.deduplicator.similarity_threshold:
                    current_group.append(j)
                    processed_indices.add(j)
            
            if len(current_group) > 1:
                duplicate_groups.append(current_group)
        
        logging.info(f"Found {len(duplicate_groups)} duplicate groups")
        return duplicate_groups
    
    def create_master_records(self, df: pd.DataFrame, duplicate_groups: List[List[int]]) -> pd.DataFrame:
        """Create master records from duplicate groups."""
        master_records = []
        
        for group in duplicate_groups:
            # Select the record with most complete information as master
            group_records = df.iloc[group]
            
            # Score completeness (non-null values)
            completeness_scores = group_records.isnull().sum(axis=1)
            master_idx = completeness_scores.idxmin()
            master_record = df.iloc[master_idx].copy()
            
            # Add metadata about the group
            master_record['duplicate_count'] = len(group)
            master_record['merged_from_files'] = list(group_records['source_file'].unique())
            master_record['confidence_score'] = self._calculate_group_confidence(group_records)
            
            master_records.append(master_record)
        
        return pd.DataFrame(master_records)
    
    def _calculate_group_confidence(self, group_records: pd.DataFrame) -> float:
        """Calculate confidence score for a duplicate group."""
        # Higher confidence if more records agree on key fields
        name_agreement = len(group_records['company_name'].unique()) == 1
        website_agreement = len(group_records['website'].unique()) == 1
        
        base_score = 0.7
        if name_agreement:
            base_score += 0.2
        if website_agreement:
            base_score += 0.1
            
        return min(1.0, base_score)
    
    def generate_excel_report(self, df: pd.DataFrame, output_path: str):
        """Generate comprehensive Excel report with multiple sheets."""
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            # Summary sheet
            duplicate_groups = self.find_duplicate_groups(df)
            master_records = self.create_master_records(df, duplicate_groups)
            
            summary_data = {
                'Metric': [
                    'Total Companies',
                    'Unique Companies (after deduplication)',
                    'Duplicate Groups Found',
                    'Total Duplicates Removed',
                    'Deduplication Rate'
                ],
                'Value': [
                    len(df),
                    len(df) - sum(len(group) - 1 for group in duplicate_groups),
                    len(duplicate_groups),
                    sum(len(group) - 1 for group in duplicate_groups),
                    f"{(sum(len(group) - 1 for group in duplicate_groups) / len(df) * 100):.1f}%"
                ]
            }
            
            pd.DataFrame(summary_data).to_excel(writer, sheet_name='Summary', index=False)
            
            # Master records (deduplicated)
            master_records.to_excel(writer, sheet_name='Deduplicated_Companies', index=False)
            
            # Duplicate groups detail
            duplicate_details = []
            for i, group in enumerate(duplicate_groups):
                for idx in group:
                    record = df.iloc[idx].copy()
                    record['group_id'] = i + 1
                    record['is_master'] = idx == group[0]  # First record as master
                    duplicate_details.append(record)
            
            if duplicate_details:
                pd.DataFrame(duplicate_details).to_excel(writer, sheet_name='Duplicate_Groups', index=False)
            
            # Original data with duplicate flags
            df_flagged = df.copy()
            df_flagged['is_duplicate'] = False
            df_flagged['group_id'] = None
            
            for i, group in enumerate(duplicate_groups):
                df_flagged.loc[group, 'is_duplicate'] = True
                df_flagged.loc[group, 'group_id'] = i + 1
                df_flagged.loc[group[0], 'is_duplicate'] = False  # Master is not duplicate
            
            df_flagged.to_excel(writer, sheet_name='Original_Data_Flagged', index=False)
        
        logging.info(f"Excel report generated: {output_path}")

# Usage example
config = {
    'similarity_threshold': 0.85,
    'input_files': [
        'companies_dataset_1.xlsx',
        'companies_dataset_2.xlsx'
    ],
    'output_file': 'deduplicated_companies_report.xlsx'
}

# Run deduplication
deduplicator = ExcelCompanyDeduplicator(config)
combined_df = deduplicator.load_excel_files(config['input_files'])
deduplicator.generate_excel_report(combined_df, config['output_file'])
```

This provides:
- Multi-file Excel processing
- Advanced fuzzy matching with multiple algorithms
- Confidence scoring for duplicate groups
- Master record selection based on data completeness
- Comprehensive Excel report with multiple sheets
- Detailed duplicate group analysis

### User (14:32:10)
Perfect! This is exactly what I need for my company matching project. The Excel output with multiple sheets will be very useful for review.

---

*This conversation demonstrates advanced company deduplication techniques specifically designed for Excel-based workflows, with production-ready fuzzy matching and comprehensive reporting capabilities.*