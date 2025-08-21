# Advanced Config-Driven Architecture for Automation

## Project Overview

Production-ready config-driven architecture using **Hydra** for building scalable, maintainable automation tools. This approach demonstrates professional "clean, config-driven Python scripts" architecture for enterprise clients, applied to complex data processing and ML pipelines with **fast runtimes** and **modular design**.

## Technical Architecture

### Core Pattern: Universal Script + Hierarchical Configs

The architecture uses a single universal script that can execute any transformation or automation task based on configuration, providing maximum flexibility with minimal code duplication.

```python
# scripts/universal_step.py - Single script handles all automation tasks
import logging
from typing import Any, Callable
import hydra
from omegaconf import OmegaConf
from dependencies.config_schemas.RootConfig import RootConfig

@hydra.main(version_base=None, config_path="../configs", config_name="config")
def main(cfg: RootConfig) -> None:
    """Universal automation script - executes any task based on configuration."""
    
    # Dynamic imports based on config
    transformation_module = importlib.import_module(
        f"dependencies.{cfg.setup.script_base_name}"
    )
    transformation_func = getattr(transformation_module, cfg.setup.script_base_name)
    
    # Setup logging with config-driven parameters
    setup_logging(cfg.logging_utils)
    logger = logging.getLogger(__name__)
    
    # Execute transformation with full config injection
    result = transformation_func(cfg)
    
    # Log and validate results
    logger.info(f"Completed {cfg.setup.script_base_name} successfully")
    
if __name__ == "__main__":
    main()
```

### Hierarchical Configuration System

```yaml
# configs/config.yaml - Master configuration with defaults
defaults:
  - transformations: base              # Data processing configs
  - data_versions: base               # Version control
  - logging_utils: base               # Logging configuration  
  - io_policy: base                   # Input/output policies
  - model_params: base                # Algorithm parameters
  - pipeline: orchestrate_dvc_flow    # Pipeline orchestration
  - _self_

# Dynamic runtime parameters
run_id_outputs: ${now:%Y%m%d_%H%M%S}  # Unique timestamps
cmd_python: "$CMD_PYTHON"             # Environment variables
rng_seed: 42                          # Reproducibility
universal_step_script: "scripts/universal_step.py"
```

### Modular Transformation Configs

```yaml
# configs/transformations/company_matching.yaml
# @package _global_
defaults:
  - base

transformation_name: "company_matching"
similarity_threshold: 0.85
batch_size: 1000

input_files:
  - "${paths.data_dir}/companies_dataset_1.xlsx"
  - "${paths.data_dir}/companies_dataset_2.xlsx"

output_file: "${paths.output_dir}/matched_companies_${run_id_outputs}.xlsx"

matching_rules:
  primary_fields: ["company_name", "website"]
  secondary_fields: ["email_domain", "phone"]
  fuzzy_threshold: 0.8
  exact_match_fields: ["tax_id"]

performance:
  parallel_processing: true
  max_workers: 4
  chunk_size: 500
```

```yaml
# configs/transformations/news_digest.yaml  
# @package _global_
defaults:
  - base

transformation_name: "news_digest"
schedule: "weekly"
digest_day: "monday"

tracked_companies:
  - name: "Investment Firm Alpha"
    keywords: ["investment", "private equity", "portfolio"]
    priority: "high"
  - name: "Microsoft"
    keywords: ["Microsoft", "Azure", "cloud"]
    priority: "medium"

news_sources:
  - url: "https://feeds.feedburner.com/TechCrunch"
    weight: 0.9
  - url: "https://feeds.reuters.com/reuters/businessNews"
    weight: 0.8

output_format:
  excel_file: "${paths.output_dir}/weekly_digest_${run_id_outputs}.xlsx"
  email_enabled: false
  max_articles_per_company: 10

filtering:
  min_relevance_score: 0.3
  exclude_keywords: ["advertisement", "sponsored"]
  boost_keywords: ["acquisition", "merger", "funding"]
```

## Professional Code Organization

### Dependency Structure

```
dependencies/
├── config_schemas/
│   └── RootConfig.py          # Type-safe configuration schemas
├── automation/
│   ├── company_matching.py    # Company deduplication logic
│   └── news_digest.py         # News collection and filtering
├── io/
│   ├── excel_processor.py     # Excel I/O operations
│   └── data_validator.py      # Input validation
├── logging_utils/
│   ├── setup_logging.py       # Centralized logging setup
│   └── log_function_call.py   # Decorator for function logging
└── tests/
    ├── check_required_columns.py
    └── validate_output_format.py
```

### Type-Safe Configuration Schema

```python
# dependencies/config_schemas/RootConfig.py
from dataclasses import dataclass
from typing import Dict, List, Optional
from hydra.core.config_store import ConfigStore

@dataclass 
class TransformationConfig:
    transformation_name: str
    batch_size: int = 1000
    parallel_processing: bool = True
    max_workers: int = 4

@dataclass
class CompanyMatchingConfig(TransformationConfig):
    similarity_threshold: float = 0.85
    input_files: List[str] = None
    output_file: str = None
    matching_rules: Dict = None

@dataclass
class NewsDigestConfig(TransformationConfig):
    schedule: str = "weekly"
    tracked_companies: List[Dict] = None
    news_sources: List[Dict] = None
    output_format: Dict = None

@dataclass
class RootConfig:
    transformations: TransformationConfig
    run_id_outputs: str
    cmd_python: str
    rng_seed: int = 42

# Register schemas for validation
cs = ConfigStore.instance()
cs.store(name="config", node=RootConfig)
cs.store(group="transformations", name="company_matching", node=CompanyMatchingConfig)
cs.store(group="transformations", name="news_digest", node=NewsDigestConfig)
```

## Fast Runtime Optimizations

### Performance-First Design

```python
# dependencies/automation/company_matching.py
import pandas as pd
import numpy as np
from typing import Dict, List
import logging
from concurrent.futures import ProcessPoolExecutor
from functools import partial

def company_matching(cfg: RootConfig) -> Dict[str, Any]:
    """High-performance company matching with config-driven parameters."""
    
    logger = logging.getLogger(__name__)
    start_time = time.time()
    
    # Load data with optimized dtypes
    datasets = load_datasets_optimized(cfg.transformations.input_files)
    
    # Parallel processing for large datasets
    if cfg.transformations.parallel_processing:
        matches = parallel_company_matching(
            datasets, 
            cfg.transformations.max_workers,
            cfg.transformations.similarity_threshold
        )
    else:
        matches = sequential_company_matching(datasets, cfg.transformations.similarity_threshold)
    
    # Generate Excel output with professional formatting
    output_file = generate_excel_report(matches, cfg.transformations.output_file)
    
    runtime = time.time() - start_time
    logger.info(f"Company matching completed in {runtime:.2f}s - {len(matches)} matches found")
    
    # Performance assertion for CI/CD
    assert runtime < 60, f"Runtime exceeded threshold: {runtime:.2f}s"
    
    return {
        "matches_found": len(matches),
        "runtime_seconds": runtime,
        "output_file": output_file
    }

def parallel_company_matching(datasets: List[pd.DataFrame], 
                             max_workers: int, 
                             threshold: float) -> List[Dict]:
    """Parallel processing for fast company matching."""
    
    # Chunk data for parallel processing
    chunk_size = 1000
    chunks = [datasets[0][i:i+chunk_size] for i in range(0, len(datasets[0]), chunk_size)]
    
    # Parallel execution
    match_func = partial(match_companies_chunk, dataset2=datasets[1], threshold=threshold)
    
    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        chunk_results = list(executor.map(match_func, chunks))
    
    # Combine results
    all_matches = []
    for chunk_matches in chunk_results:
        all_matches.extend(chunk_matches)
    
    return all_matches
```

### Memory-Efficient Data Processing

```python
def load_datasets_optimized(file_paths: List[str]) -> List[pd.DataFrame]:
    """Load Excel files with memory optimization."""
    
    datasets = []
    for file_path in file_paths:
        # Read with optimized dtypes
        df = pd.read_excel(
            file_path,
            dtype_backend='pyarrow',  # Fast arrow backend
            engine='openpyxl'
        )
        
        # Optimize memory usage
        df = optimize_dtypes(df)
        datasets.append(df)
    
    return datasets

def optimize_dtypes(df: pd.DataFrame) -> pd.DataFrame:
    """Optimize pandas dtypes for memory efficiency."""
    
    for col in df.columns:
        if df[col].dtype == 'object':
            # Convert to category if low cardinality
            if df[col].nunique() / len(df) < 0.5:
                df[col] = df[col].astype('category')
        elif df[col].dtype == 'int64':
            df[col] = pd.to_numeric(df[col], downcast='integer')
        elif df[col].dtype == 'float64':
            df[col] = pd.to_numeric(df[col], downcast='float')
    
    return df
```

## Pipeline Orchestration

### DVC Integration for Reproducibility

```yaml
# dvc.yaml - Automated pipeline execution
stages:
  company_matching:
    cmd: >
      $CMD_PYTHON scripts/universal_step.py 
      transformations=company_matching 
      data_versions.input=v1 
      data_versions.output=v2
    deps:
      - scripts/universal_step.py
      - configs/transformations/company_matching.yaml
      - dependencies/automation/company_matching.py
      - data/v1/companies_raw.xlsx
    outs:
      - data/v2/companies_matched.xlsx
      - data/v2/matching_report.xlsx

  news_digest:
    cmd: >
      $CMD_PYTHON scripts/universal_step.py 
      transformations=news_digest 
      schedule.run_weekly=true
    deps:
      - scripts/universal_step.py
      - configs/transformations/news_digest.yaml
      - dependencies/automation/news_digest.py
    outs:
      - data/news_digest/weekly_digest_${run_id_outputs}.xlsx
```

## Relevance to Financial Services Automation

### Direct Application to Enterprise Needs

This config-driven architecture directly addresses enterprise automation requirements:

1. **"Clean, config-driven Python scripts"** ✅
   - Universal script pattern eliminates code duplication
   - All parameters externalized to YAML configs
   - Type-safe configuration schemas prevent errors

2. **"Fast runtimes"** ✅  
   - Parallel processing with configurable worker count
   - Memory optimization for large Excel files
   - Performance assertions in CI/CD pipeline

3. **"Company matching/dedup across Excel datasets"** ✅
   - Ready-to-use company matching configuration template
   - Fuzzy matching with configurable thresholds
   - Excel I/O optimization for large datasets

4. **"Weekly news digest for tracked companies"** ✅
   - Schedulable news digest configuration
   - RSS feed integration with relevance scoring
   - Professional Excel output formatting

### Scalability & Maintainability

- **Easy to extend**: Add new automation tasks by creating config files
- **Environment agnostic**: Same code works across dev/staging/prod via configs  
- **Team collaboration**: Non-technical users can modify behavior via YAML
- **CI/CD ready**: Automated testing and validation built-in

This architecture provides exactly the foundation enterprises need for their automation tools while maintaining professional standards for performance, maintainability, and scalability.