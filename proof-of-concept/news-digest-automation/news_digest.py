#!/usr/bin/env python3
"""
Weekly News Digest Automation Tool

This script demonstrates automated news collection and digest generation for tracked companies,
specifically designed for financial services automation requirements. It handles:
- RSS feed monitoring for multiple companies
- Intelligent article filtering and relevance scoring
- Professional Excel output with formatted reports
- Configurable scheduling for weekly automation

Author: Tobias Klein  
Purpose: Financial Services Automation - Python Data Processing
"""

import pandas as pd
import yaml
import argparse
import feedparser
import requests
from bs4 import BeautifulSoup
from pathlib import Path
import re
import logging
from typing import Dict, List, Tuple, Optional
from datetime import datetime, timedelta
import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment
from openpyxl.utils.dataframe import dataframe_to_rows
import schedule
import time

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class NewsDigestGenerator:
    """
    Automated news digest system for company tracking.
    
    Features:
    - Multi-source RSS feed monitoring
    - Intelligent keyword matching and relevance scoring
    - Professional Excel report generation
    - Configurable filtering and company tracking
    - Weekly automation with scheduling
    """
    
    def __init__(self, config_path: str):
        """Initialize the news digest generator with configuration."""
        self.config = self._load_config(config_path)
        self.articles = []
        self.company_summaries = {}
        
    def _load_config(self, config_path: str) -> Dict:
        """Load configuration from YAML file."""
        with open(config_path, 'r') as file:
            config = yaml.safe_load(file)
        logger.info(f"Loaded configuration from {config_path}")
        return config
    
    def _calculate_relevance_score(self, article: Dict, company: Dict) -> float:
        """Calculate relevance score for an article to a company."""
        title = article.get('title', '').lower()
        summary = article.get('summary', '').lower()
        content = f"{title} {summary}"
        
        score = 0.0
        total_keywords = len(company['keywords'])
        
        # Check for company keywords
        for keyword in company['keywords']:
            if keyword.lower() in content:
                score += 1.0 / total_keywords
        
        # Boost score for important keywords
        boost_keywords = self.config['filtering']['boost_keywords']
        for keyword in boost_keywords:
            if keyword.lower() in content:
                score += 0.1
        
        # Reduce score for excluded keywords  
        exclude_keywords = self.config['filtering']['exclude_keywords']
        for keyword in exclude_keywords:
            if keyword.lower() in content:
                score -= 0.2
        
        return max(0.0, min(1.0, score))
    
    def _fetch_feed_articles(self, feed_url: str, feed_name: str) -> List[Dict]:
        """Fetch articles from an RSS feed."""
        try:
            logger.info(f"Fetching articles from {feed_name}: {feed_url}")
            feed = feedparser.parse(feed_url)
            
            articles = []
            lookback_date = datetime.now() - timedelta(days=self.config['processing']['lookback_days'])
            
            for entry in feed.entries:
                # Parse publication date
                pub_date = None
                if hasattr(entry, 'published_parsed') and entry.published_parsed:
                    pub_date = datetime(*entry.published_parsed[:6])
                elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                    pub_date = datetime(*entry.updated_parsed[:6])
                
                # Skip old articles
                if pub_date and pub_date < lookback_date:
                    continue
                
                article = {
                    'title': entry.get('title', ''),
                    'link': entry.get('link', ''),
                    'summary': entry.get('summary', ''),
                    'published': pub_date.isoformat() if pub_date else datetime.now().isoformat(),
                    'source': feed_name,
                    'source_url': feed_url
                }
                
                articles.append(article)
            
            logger.info(f"Fetched {len(articles)} articles from {feed_name}")
            return articles
            
        except Exception as e:
            logger.error(f"Error fetching feed {feed_name}: {str(e)}")
            return []
    
    def collect_news_articles(self) -> None:
        """Collect news articles from all configured sources."""
        logger.info("Starting news article collection...")
        
        all_articles = []
        
        # Collect from default feeds
        for feed in self.config['news_sources']['default_feeds']:
            articles = self._fetch_feed_articles(feed['url'], feed['name'])
            
            # Add source weight to articles
            for article in articles:
                article['source_weight'] = feed['weight']
            
            all_articles.extend(articles)
        
        # Collect from company-specific sources
        for company in self.config['companies']['tracked_companies']:
            if 'sources' in company:
                for source_url in company['sources']:
                    # Extract feed name from URL or use company name
                    feed_name = f"{company['name']} Feed"
                    articles = self._fetch_feed_articles(source_url, feed_name)
                    
                    for article in articles:
                        article['source_weight'] = 1.0
                        article['company_specific'] = company['name']
                    
                    all_articles.extend(articles)
        
        self.articles = all_articles
        logger.info(f"Collected {len(self.articles)} total articles")
    
    def filter_and_score_articles(self) -> None:
        """Filter articles by relevance and calculate scores for each company."""
        logger.info("Filtering and scoring articles...")
        
        min_score = self.config['processing']['min_relevance_score']
        max_articles = self.config['processing']['max_articles_per_company']
        
        for company in self.config['companies']['tracked_companies']:
            company_name = company['name']
            company_articles = []
            
            for article in self.articles:
                relevance_score = self._calculate_relevance_score(article, company)
                
                if relevance_score >= min_score:
                    article_copy = article.copy()
                    article_copy['relevance_score'] = relevance_score
                    article_copy['company'] = company_name
                    company_articles.append(article_copy)
            
            # Sort by relevance score and limit results
            company_articles.sort(key=lambda x: x['relevance_score'], reverse=True)
            company_articles = company_articles[:max_articles]
            
            self.company_summaries[company_name] = company_articles
            logger.info(f"{company_name}: {len(company_articles)} relevant articles")
    
    def _style_excel_workbook(self, writer, sheet_name: str, df: pd.DataFrame, is_summary: bool = False):
        """Apply professional styling to Excel sheets."""
        worksheet = writer.sheets[sheet_name]
        
        # Header styling
        header_fill = PatternFill(start_color="2F75B5", end_color="2F75B5", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True)
        
        for cell in worksheet[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
        
        # Adjust column widths
        column_widths = {
            'Title': 50,
            'Company': 15,
            'Source': 15,
            'Relevance Score': 15,
            'Published': 20,
            'Link': 60,
            'Summary': 80
        }
        
        for col_num, column in enumerate(worksheet.columns, 1):
            column_letter = openpyxl.utils.get_column_letter(col_num)
            header_value = worksheet.cell(row=1, column=col_num).value
            
            if header_value in column_widths:
                worksheet.column_dimensions[column_letter].width = column_widths[header_value]
            else:
                worksheet.column_dimensions[column_letter].width = 20
        
        # Add alternating row colors for better readability
        light_fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
        
        for row_num in range(2, len(df) + 2):
            if row_num % 2 == 0:
                for col_num in range(1, len(df.columns) + 1):
                    worksheet.cell(row=row_num, column=col_num).fill = light_fill
        
        # Freeze header row
        worksheet.freeze_panes = "A2"
    
    def generate_excel_report(self) -> str:
        """Generate comprehensive Excel report with news digest."""
        logger.info("Generating Excel report...")
        
        # Create output directory
        output_dir = Path("output-samples")
        output_dir.mkdir(exist_ok=True)
        
        # Generate filename with current date
        date_str = datetime.now().strftime("%Y-%m-%d")
        output_file = self.config['output_settings']['excel_file'].format(date=date_str)
        
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            # Create summary sheet
            summary_data = []
            all_articles = []
            
            for company_name, articles in self.company_summaries.items():
                summary_data.append({
                    'Company': company_name,
                    'Articles Found': len(articles),
                    'Avg Relevance Score': f"{sum(a['relevance_score'] for a in articles) / len(articles):.3f}" if articles else "0.000",
                    'Top Article': articles[0]['title'][:50] + "..." if articles else "No articles",
                    'Last Updated': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                })
                
                # Prepare detailed articles for individual sheets
                for article in articles:
                    all_articles.append({
                        'Company': company_name,
                        'Title': article['title'],
                        'Source': article['source'],
                        'Relevance Score': f"{article['relevance_score']:.3f}",
                        'Published': article['published'][:10],  # Date only
                        'Link': article['link'],
                        'Summary': article['summary'][:200] + "..." if len(article['summary']) > 200 else article['summary']
                    })
            
            # Write summary sheet
            if summary_data:
                summary_df = pd.DataFrame(summary_data)
                summary_df.to_excel(writer, sheet_name='Summary', index=False)
                self._style_excel_workbook(writer, 'Summary', summary_df, is_summary=True)
            
            # Write all articles sheet
            if all_articles:
                all_df = pd.DataFrame(all_articles)
                all_df.to_excel(writer, sheet_name='All Articles', index=False)
                self._style_excel_workbook(writer, 'All Articles', all_df)
            
            # Write individual company sheets
            for company_name, articles in self.company_summaries.items():
                if articles:
                    company_df = pd.DataFrame([{
                        'Title': a['title'],
                        'Source': a['source'],
                        'Relevance Score': f"{a['relevance_score']:.3f}",
                        'Published': a['published'][:10],
                        'Link': a['link'],
                        'Summary': a['summary'][:300] + "..." if len(a['summary']) > 300 else a['summary']
                    } for a in articles])
                    
                    # Clean sheet name (Excel has character limits)
                    safe_sheet_name = re.sub(r'[\\/*?:\[\]]', '', company_name)[:31]
                    company_df.to_excel(writer, sheet_name=safe_sheet_name, index=False)
                    self._style_excel_workbook(writer, safe_sheet_name, company_df)
        
        logger.info(f"Excel report generated: {output_file}")
        return output_file
    
    def create_weekly_digest(self) -> str:
        """Create a complete weekly news digest."""
        logger.info("Creating weekly news digest...")
        
        # Collect articles
        self.collect_news_articles()
        
        # Filter and score
        self.filter_and_score_articles()
        
        # Generate Excel report
        output_file = self.generate_excel_report()
        
        # Print summary
        total_articles = sum(len(articles) for articles in self.company_summaries.values())
        logger.info(f"Weekly digest completed!")
        logger.info(f"- Tracked companies: {len(self.company_summaries)}")
        logger.info(f"- Relevant articles: {total_articles}")
        logger.info(f"- Output file: {output_file}")
        
        return output_file

def schedule_weekly_digest(config_path: str):
    """Schedule weekly digest generation."""
    config = yaml.safe_load(open(config_path, 'r'))
    
    if config['scheduling']['auto_schedule']:
        schedule_day = config['scheduling']['schedule_day']
        schedule_time = config['scheduling']['schedule_time']
        
        def run_digest():
            generator = NewsDigestGenerator(config_path)
            generator.create_weekly_digest()
        
        getattr(schedule.every(), schedule_day).at(schedule_time).do(run_digest)
        
        logger.info(f"Scheduled weekly digest for {schedule_day} at {schedule_time}")
        
        while True:
            schedule.run_pending()
            time.sleep(3600)  # Check every hour
    else:
        logger.info("Automatic scheduling disabled in config")

def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(description='Weekly News Digest Automation Tool')
    parser.add_argument('--config', default='config.yaml',
                       help='Path to configuration file')
    parser.add_argument('--schedule', action='store_true',
                       help='Run in scheduling mode')
    
    args = parser.parse_args()
    
    try:
        if args.schedule:
            # Run in scheduling mode
            schedule_weekly_digest(args.config)
        else:
            # Run once
            generator = NewsDigestGenerator(args.config)
            output_file = generator.create_weekly_digest()
            print(f"News digest created: {output_file}")
            
    except Exception as e:
        logger.error(f"Error during news digest generation: {str(e)}")
        raise

if __name__ == "__main__":
    main()