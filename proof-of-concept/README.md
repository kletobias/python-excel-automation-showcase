# Proof of Concept Scripts

This directory contains working proof-of-concept scripts that demonstrate essential capabilities for financial services automation projects.

## 🎯 Company Matching Demo

**Directory:** `company-matching-demo/`

Demonstrates advanced company deduplication across Excel datasets with:

### Key Features
- **Fuzzy string matching** - Handles name variations like "Microsoft Corp" vs "Microsoft Corporation"
- **Domain-based matching** - Matches companies by website domains
- **Configurable similarity thresholds** - Adjustable matching precision
- **Professional Excel output** - Multiple sheets with formatted results
- **Batch processing** - Handles large datasets efficiently

### Files
- `match_companies.py` - Main processing script with advanced matching algorithms
- `config.yaml` - Configuration file with matching rules and thresholds
- `requirements.txt` - Python dependencies
- `sample-data/` - Sample Excel files for testing
- `output/` - Generated matching reports (created when script runs)

### Usage
```bash
cd company-matching-demo/
pip install -r requirements.txt
python match_companies.py --config config.yaml
```

### Output
Creates Excel reports with:
- **Matched Companies** - High-confidence matches with similarity scores
- **Unmatched Companies** - Companies without matches above threshold
- **Matching Report** - Summary statistics and confidence breakdowns

---

## 📧 News Digest Automation

**Directory:** `news-digest-automation/`

Demonstrates automated weekly news collection for tracked companies with:

### Key Features
- **Multi-source RSS monitoring** - Collects from multiple news feeds
- **Intelligent keyword matching** - Company-specific relevance scoring
- **Excel report generation** - Professional weekly digest format
- **Configurable scheduling** - Weekly automation with cron-like scheduling
- **Relevance filtering** - Configurable minimum relevance thresholds

### Files
- `news_digest.py` - Main automation script with RSS processing
- `config.yaml` - Configuration for companies, sources, and filtering
- `requirements.txt` - Python dependencies
- `output-samples/` - Sample weekly digest files (created when script runs)

### Usage
```bash
cd news-digest-automation/
pip install -r requirements.txt
python news_digest.py --config config.yaml
```

### Output
Creates Excel files with:
- **Summary Sheet** - Company overview with article counts
- **All Articles** - Combined view of all relevant articles
- **Company-specific sheets** - Individual sheets per tracked company

---

## 🚀 Technical Highlights

Both proof-of-concept scripts demonstrate:

### Production-Ready Features
- ✅ **Config-driven architecture** - YAML-based configuration management
- ✅ **Error handling** - Comprehensive exception handling with logging
- ✅ **Progress tracking** - Real-time progress bars and status updates
- ✅ **Memory efficiency** - Optimized for processing large datasets
- ✅ **Professional output** - Excel files with formatting and styling
- ✅ **Modular design** - Clean, maintainable code structure

### Enterprise Automation Requirements
- ✅ **Company matching/deduplication** - Advanced fuzzy matching algorithms
- ✅ **Weekly automation** - Scheduled news digest generation
- ✅ **Excel outputs** - Professional formatted spreadsheets
- ✅ **Fast runtimes** - Optimized processing with batch operations
- ✅ **Clean Python scripts** - Well-documented, production-ready code

### Data Processing Expertise
- ✅ **Large-scale processing** - Handles thousands of records efficiently
- ✅ **Data validation** - Robust input validation and cleaning
- ✅ **Similarity scoring** - Advanced algorithms for data matching
- ✅ **Automated workflows** - End-to-end processing pipelines

---

## 💡 Why This Matters for Financial Services

These scripts demonstrate key capabilities for enterprise automation:

1. **Company Deduplication** - The matching demo shows advanced techniques for deduplicating company data across Excel datasets with configurable precision

2. **Weekly Automation** - The news digest script demonstrates automated data collection and processing with Excel output, ideal for scheduled reporting requirements

3. **Production Quality** - Both scripts include error handling, logging, configuration management, and professional output formatting that's ready for production use

4. **Performance** - Optimized for fast runtimes with memory-efficient processing of large datasets

The combination of these proof-of-concept scripts with my portfolio projects (large-scale JSON processing, advanced pandas operations, and automation frameworks) provides comprehensive evidence of my ability to deliver production-ready automation solutions.