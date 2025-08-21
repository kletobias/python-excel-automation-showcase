#!/usr/bin/env python3
"""
Company Matching and Deduplication Tool

This script demonstrates advanced company matching capabilities across Excel datasets,
specifically designed for financial services automation requirements. It handles:
- Fuzzy string matching for company names
- Domain-based matching for websites/emails  
- Configurable similarity thresholds
- Clean Excel outputs with detailed matching reports

Author: Tobias Klein
Purpose: Financial Services Automation - Python Data Processing
"""

import pandas as pd
import yaml
import argparse
from pathlib import Path
import re
import logging
from typing import Dict, List, Tuple, Optional
from fuzzywuzzy import fuzz
import openpyxl
from openpyxl.styles import PatternFill, Font
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class CompanyMatcher:
    """
    Advanced company matching and deduplication system.
    
    Features:
    - Fuzzy string matching for company names
    - Domain extraction and matching
    - Configurable similarity thresholds
    - Batch processing for large datasets
    - Detailed matching reports with confidence scores
    """
    
    def __init__(self, config_path: str):
        """Initialize the matcher with configuration."""
        self.config = self._load_config(config_path)
        self.matches = []
        self.unmatched = []
        
    def _load_config(self, config_path: str) -> Dict:
        """Load configuration from YAML file."""
        with open(config_path, 'r') as file:
            config = yaml.safe_load(file)
        logger.info(f"Loaded configuration from {config_path}")
        return config
    
    def _normalize_company_name(self, name: str) -> str:
        """Normalize company name for better matching."""
        if pd.isna(name) or not isinstance(name, str):
            return ""
            
        # Convert to lowercase and strip whitespace
        normalized = name.lower().strip()
        
        # Remove common suffixes if configured
        if self.config['data_cleaning']['normalize_company_names']:
            suffixes = self.config['data_cleaning']['company_suffixes']
            for suffix in suffixes:
                pattern = rf'\b{re.escape(suffix.lower())}\b\.?$'
                normalized = re.sub(pattern, '', normalized).strip()
        
        # Remove extra whitespace
        normalized = re.sub(r'\s+', ' ', normalized)
        
        return normalized
    
    def _extract_domain(self, text: str) -> str:
        """Extract domain from URL or email."""
        if pd.isna(text) or not isinstance(text, str):
            return ""
            
        # Remove protocol if present
        text = re.sub(r'^https?://', '', text.lower())
        
        # Remove www prefix
        text = re.sub(r'^www\.', '', text)
        
        # Extract domain part
        if '@' in text:
            # Email format
            domain = text.split('@')[-1]
        else:
            # URL format
            domain = text.split('/')[0]
            
        return domain.strip()
    
    def _calculate_similarity(self, company1: Dict, company2: Dict) -> Tuple[float, Dict]:
        """Calculate similarity score between two companies."""
        scores = {}
        weights = self.config['matching_rules']['field_weights']
        
        # Company name similarity
        name1 = self._normalize_company_name(company1.get('company_name', ''))
        name2 = self._normalize_company_name(company2.get('company_name', ''))
        
        if name1 and name2:
            scores['company_name'] = fuzz.ratio(name1, name2) / 100.0
        else:
            scores['company_name'] = 0.0
            
        # Website domain similarity
        domain1 = self._extract_domain(company1.get('website', ''))
        domain2 = self._extract_domain(company2.get('website', ''))
        
        if domain1 and domain2:
            scores['website'] = 1.0 if domain1 == domain2 else 0.0
        else:
            scores['website'] = 0.0
            
        # Email domain similarity
        email1 = self._extract_domain(company1.get('email_domain', ''))
        email2 = self._extract_domain(company2.get('email_domain', ''))
        
        if email1 and email2:
            scores['email_domain'] = 1.0 if email1 == email2 else 0.0
        else:
            scores['email_domain'] = 0.0
        
        # Calculate weighted score
        total_score = sum(scores[field] * weights[field] 
                         for field in self.config['matching_rules']['matching_fields'])
        
        return total_score, scores
    
    def load_datasets(self) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Load Excel datasets for matching."""
        dataset1_path = self.config['input_files']['dataset_1']
        dataset2_path = self.config['input_files']['dataset_2']
        
        logger.info(f"Loading dataset 1: {dataset1_path}")
        df1 = pd.read_excel(dataset1_path)
        
        logger.info(f"Loading dataset 2: {dataset2_path}")  
        df2 = pd.read_excel(dataset2_path)
        
        logger.info(f"Dataset 1: {len(df1)} companies")
        logger.info(f"Dataset 2: {len(df2)} companies")
        
        # Apply record limit if configured
        max_records = self.config['processing'].get('max_records')
        if max_records:
            df1 = df1.head(max_records)
            df2 = df2.head(max_records)
            logger.info(f"Limited to {max_records} records per dataset")
            
        return df1, df2
    
    def find_matches(self, df1: pd.DataFrame, df2: pd.DataFrame) -> None:
        """Find matching companies between datasets."""
        threshold = self.config['matching_rules']['similarity_threshold']
        batch_size = self.config['processing']['batch_size']
        
        logger.info(f"Finding matches with threshold {threshold}")
        
        matched_indices = set()
        
        for i, company1 in df1.iterrows():
            if i % 100 == 0:
                logger.info(f"Processing company {i+1}/{len(df1)}")
                
            best_match = None
            best_score = 0.0
            best_details = {}
            
            for j, company2 in df2.iterrows():
                if j in matched_indices:
                    continue
                    
                score, score_details = self._calculate_similarity(
                    company1.to_dict(), company2.to_dict()
                )
                
                if score > best_score:
                    best_score = score
                    best_match = j
                    best_details = score_details
            
            if best_score >= threshold:
                # Found a match
                matched_indices.add(best_match)
                
                match_record = {
                    'dataset1_index': i,
                    'dataset2_index': best_match,
                    'similarity_score': best_score,
                    'company1_name': company1.get('company_name', ''),
                    'company2_name': df2.iloc[best_match].get('company_name', ''),
                    'company1_website': company1.get('website', ''),
                    'company2_website': df2.iloc[best_match].get('website', ''),
                    'name_similarity': best_details.get('company_name', 0),
                    'website_match': best_details.get('website', 0),
                    'email_match': best_details.get('email_domain', 0),
                    'match_timestamp': datetime.now().isoformat()
                }
                
                self.matches.append(match_record)
            else:
                # No match found
                self.unmatched.append({
                    'dataset': 'dataset1',
                    'index': i,
                    'company_name': company1.get('company_name', ''),
                    'website': company1.get('website', ''),
                    'best_score': best_score,
                    'timestamp': datetime.now().isoformat()
                })
        
        # Add unmatched companies from dataset2
        for j, company2 in df2.iterrows():
            if j not in matched_indices:
                self.unmatched.append({
                    'dataset': 'dataset2', 
                    'index': j,
                    'company_name': company2.get('company_name', ''),
                    'website': company2.get('website', ''),
                    'best_score': 0.0,
                    'timestamp': datetime.now().isoformat()
                })
        
        logger.info(f"Found {len(self.matches)} matches")
        logger.info(f"Found {len(self.unmatched)} unmatched companies")
    
    def _style_excel_sheet(self, writer, sheet_name: str, df: pd.DataFrame):
        """Apply professional styling to Excel sheets."""
        worksheet = writer.sheets[sheet_name]
        
        # Header styling
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True)
        
        for cell in worksheet[1]:
            cell.fill = header_fill
            cell.font = header_font
        
        # Auto-adjust column widths
        for column in worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
                    
            adjusted_width = min(max_length + 2, 50)
            worksheet.column_dimensions[column_letter].width = adjusted_width
    
    def save_results(self) -> None:
        """Save matching results to Excel files."""
        output_dir = Path("output")
        output_dir.mkdir(exist_ok=True)
        
        # Save matched companies
        if self.matches:
            matches_df = pd.DataFrame(self.matches)
            matches_path = self.config['output_files']['matched_companies']
            
            with pd.ExcelWriter(matches_path, engine='openpyxl') as writer:
                matches_df.to_excel(writer, sheet_name='Matches', index=False)
                self._style_excel_sheet(writer, 'Matches', matches_df)
                
            logger.info(f"Saved {len(self.matches)} matches to {matches_path}")
        
        # Save unmatched companies  
        if self.unmatched:
            unmatched_df = pd.DataFrame(self.unmatched)
            unmatched_path = self.config['output_files']['unmatched_companies']
            
            with pd.ExcelWriter(unmatched_path, engine='openpyxl') as writer:
                unmatched_df.to_excel(writer, sheet_name='Unmatched', index=False)
                self._style_excel_sheet(writer, 'Unmatched', unmatched_df)
                
            logger.info(f"Saved {len(self.unmatched)} unmatched companies to {unmatched_path}")
        
        # Create summary report
        self._create_matching_report()
    
    def _create_matching_report(self) -> None:
        """Create a comprehensive matching report."""
        report_data = {
            'Metric': [
                'Total Matches Found',
                'Total Unmatched Companies',
                'Average Similarity Score',
                'High Confidence Matches (>0.9)',
                'Medium Confidence Matches (0.8-0.9)',
                'Low Confidence Matches (<0.8)',
                'Processing Timestamp'
            ],
            'Value': [
                len(self.matches),
                len(self.unmatched),
                f"{sum(m['similarity_score'] for m in self.matches) / len(self.matches):.3f}" if self.matches else "0.000",
                len([m for m in self.matches if m['similarity_score'] > 0.9]),
                len([m for m in self.matches if 0.8 <= m['similarity_score'] <= 0.9]),
                len([m for m in self.matches if m['similarity_score'] < 0.8]),
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ]
        }
        
        report_df = pd.DataFrame(report_data)
        report_path = self.config['output_files']['matching_report']
        
        with pd.ExcelWriter(report_path, engine='openpyxl') as writer:
            report_df.to_excel(writer, sheet_name='Summary', index=False)
            self._style_excel_sheet(writer, 'Summary', report_df)
            
        logger.info(f"Created matching report: {report_path}")

def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(description='Company Matching and Deduplication Tool')
    parser.add_argument('--config', default='config.yaml', 
                       help='Path to configuration file')
    
    args = parser.parse_args()
    
    try:
        # Initialize matcher
        matcher = CompanyMatcher(args.config)
        
        # Load datasets
        df1, df2 = matcher.load_datasets()
        
        # Find matches
        matcher.find_matches(df1, df2)
        
        # Save results
        matcher.save_results()
        
        logger.info("Company matching completed successfully!")
        
    except Exception as e:
        logger.error(f"Error during company matching: {str(e)}")
        raise

if __name__ == "__main__":
    main()