---
conversation_id: "01H8K9M7N3P4Q5R6S7T8U9V0W1"
title: "Python Data Processing Pipeline Design"
created_date: "2024-08-15T10:30:45Z"
updated_date: "2024-08-15T11:15:22Z"
message_count: 12
model_used: "claude-3-sonnet"
conversation_tags: ["python", "data-processing", "pipeline", "pandas", "automation"]
total_characters: 4567
has_code_blocks: true
---

# Python Data Processing Pipeline Design

**Conversation Date:** August 15, 2024  
**Messages:** 12  
**Duration:** 45 minutes

## Summary

Discussion about designing an efficient data processing pipeline for handling large CSV datasets. Covers pandas optimization techniques, memory management, and batch processing strategies.

---

## Messages

### User (10:30:45)
I need to design a data processing pipeline that can handle CSV files with 100K+ rows efficiently. What's the best approach using pandas?

### Assistant (10:31:12)
For large CSV files, I recommend a batch processing approach with pandas. Here's an efficient pipeline design:

```python
import pandas as pd
import logging
from pathlib import Path

def process_large_csv(file_path, batch_size=10000):
    """Process large CSV files in batches to manage memory."""
    
    logger = logging.getLogger(__name__)
    processed_data = []
    
    # Read CSV in chunks
    for chunk_num, chunk in enumerate(pd.read_csv(file_path, chunksize=batch_size)):
        logger.info(f"Processing chunk {chunk_num + 1}")
        
        # Apply data cleaning and transformations
        cleaned_chunk = clean_data(chunk)
        
        # Accumulate results
        processed_data.append(cleaned_chunk)
    
    # Combine all processed chunks
    final_df = pd.concat(processed_data, ignore_index=True)
    return final_df

def clean_data(df):
    """Apply data cleaning operations to a chunk."""
    # Remove duplicates
    df = df.drop_duplicates()
    
    # Handle missing values
    df = df.fillna(method='forward')
    
    # Standardize column names
    df.columns = df.columns.str.lower().str.replace(' ', '_')
    
    return df
```

### User (10:33:45)
That looks good. How can I optimize memory usage further and add progress tracking?

### Assistant (10:35:20)
Here are additional optimizations for memory efficiency and progress tracking:

```python
import pandas as pd
import logging
from tqdm import tqdm
import gc

def optimized_csv_processor(file_path, batch_size=10000, output_path=None):
    """Memory-optimized CSV processor with progress tracking."""
    
    # Configure logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    
    # Get total rows for progress bar
    total_rows = sum(1 for _ in open(file_path)) - 1  # Subtract header
    total_chunks = (total_rows + batch_size - 1) // batch_size
    
    # Process chunks with progress bar
    with tqdm(total=total_chunks, desc="Processing chunks") as pbar:
        chunk_results = []
        
        for chunk_num, chunk in enumerate(pd.read_csv(file_path, chunksize=batch_size)):
            # Optimize data types to reduce memory
            chunk = optimize_dtypes(chunk)
            
            # Apply transformations
            processed_chunk = apply_business_logic(chunk)
            
            # Save intermediate results if output path provided
            if output_path:
                chunk_file = f"{output_path}_chunk_{chunk_num}.parquet"
                processed_chunk.to_parquet(chunk_file, index=False)
            else:
                chunk_results.append(processed_chunk)
            
            # Update progress
            pbar.update(1)
            pbar.set_postfix({
                'Rows': len(processed_chunk),
                'Memory': f"{processed_chunk.memory_usage(deep=True).sum() / 1024**2:.1f}MB"
            })
            
            # Force garbage collection
            del chunk, processed_chunk
            gc.collect()
    
    # Combine results if not saving incrementally
    if not output_path:
        logger.info("Combining all chunks...")
        final_df = pd.concat(chunk_results, ignore_index=True)
        return final_df
    else:
        logger.info(f"Chunks saved to {output_path}_chunk_*.parquet")
        return None

def optimize_dtypes(df):
    """Optimize pandas data types to reduce memory usage."""
    for col in df.columns:
        if df[col].dtype == 'object':
            # Try to convert to category if few unique values
            if df[col].nunique() / len(df) < 0.5:
                df[col] = df[col].astype('category')
        elif df[col].dtype == 'int64':
            # Downcast integers
            df[col] = pd.to_numeric(df[col], downcast='integer')
        elif df[col].dtype == 'float64':
            # Downcast floats
            df[col] = pd.to_numeric(df[col], downcast='float')
    
    return df
```

This approach provides:
- Memory optimization through data type downcasting
- Progress tracking with tqdm
- Optional incremental saving to avoid memory overflow
- Garbage collection to free memory between chunks
- Detailed logging for monitoring

### User (10:38:15)
Perfect! How would I integrate this into a larger automation pipeline with error handling and configuration management?

### Assistant (10:40:33)
Here's how to build this into a production-ready automation pipeline:

```python
import yaml
import logging
from pathlib import Path
from typing import Dict, List, Optional
import pandas as pd
from dataclasses import dataclass
import traceback

@dataclass
class PipelineConfig:
    """Configuration class for the data processing pipeline."""
    input_path: str
    output_path: str
    batch_size: int = 10000
    file_pattern: str = "*.csv"
    enable_logging: bool = True
    log_level: str = "INFO"
    max_retries: int = 3
    backup_enabled: bool = True

class DataProcessingPipeline:
    """Production-ready data processing pipeline with error handling."""
    
    def __init__(self, config_path: str):
        self.config = self._load_config(config_path)
        self._setup_logging()
        self.logger = logging.getLogger(__name__)
        
    def _load_config(self, config_path: str) -> PipelineConfig:
        """Load configuration from YAML file."""
        with open(config_path, 'r') as file:
            config_dict = yaml.safe_load(file)
        return PipelineConfig(**config_dict)
    
    def _setup_logging(self):
        """Configure logging based on configuration."""
        if self.config.enable_logging:
            logging.basicConfig(
                level=getattr(logging, self.config.log_level),
                format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                handlers=[
                    logging.FileHandler('pipeline.log'),
                    logging.StreamHandler()
                ]
            )
    
    def run_pipeline(self) -> Dict[str, any]:
        """Execute the complete data processing pipeline."""
        results = {
            'processed_files': 0,
            'failed_files': 0,
            'errors': [],
            'total_rows_processed': 0
        }
        
        try:
            input_path = Path(self.config.input_path)
            files_to_process = list(input_path.glob(self.config.file_pattern))
            
            self.logger.info(f"Found {len(files_to_process)} files to process")
            
            for file_path in files_to_process:
                try:
                    rows_processed = self._process_single_file(file_path)
                    results['processed_files'] += 1
                    results['total_rows_processed'] += rows_processed
                    
                except Exception as e:
                    error_msg = f"Failed to process {file_path}: {str(e)}"
                    self.logger.error(error_msg)
                    results['failed_files'] += 1
                    results['errors'].append(error_msg)
                    
                    # Save detailed error trace
                    with open(f"error_{file_path.stem}.log", 'w') as f:
                        f.write(traceback.format_exc())
            
            self.logger.info(f"Pipeline completed. Processed: {results['processed_files']}, Failed: {results['failed_files']}")
            return results
            
        except Exception as e:
            self.logger.critical(f"Pipeline failed: {str(e)}")
            raise
    
    def _process_single_file(self, file_path: Path) -> int:
        """Process a single CSV file with retry logic."""
        for attempt in range(self.config.max_retries):
            try:
                self.logger.info(f"Processing {file_path} (attempt {attempt + 1})")
                
                # Create backup if enabled
                if self.config.backup_enabled:
                    self._create_backup(file_path)
                
                # Process the file
                result_df = optimized_csv_processor(
                    file_path, 
                    batch_size=self.config.batch_size,
                    output_path=self._get_output_path(file_path)
                )
                
                row_count = len(result_df) if result_df is not None else 0
                self.logger.info(f"Successfully processed {file_path}: {row_count} rows")
                return row_count
                
            except Exception as e:
                if attempt == self.config.max_retries - 1:
                    raise
                self.logger.warning(f"Attempt {attempt + 1} failed for {file_path}: {str(e)}")
                time.sleep(2 ** attempt)  # Exponential backoff
        
        return 0
    
    def _create_backup(self, file_path: Path):
        """Create backup of original file."""
        backup_path = Path(self.config.output_path) / "backups" / f"{file_path.stem}_backup{file_path.suffix}"
        backup_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(file_path, backup_path)
        self.logger.debug(f"Created backup: {backup_path}")
    
    def _get_output_path(self, input_file: Path) -> str:
        """Generate output path for processed file."""
        output_dir = Path(self.config.output_path)
        output_dir.mkdir(parents=True, exist_ok=True)
        return str(output_dir / f"{input_file.stem}_processed")

# Configuration file (config.yaml)
"""
input_path: "/data/raw_csv_files"
output_path: "/data/processed"
batch_size: 15000
file_pattern: "*.csv"
enable_logging: true
log_level: "INFO"
max_retries: 3
backup_enabled: true
"""

# Usage example
if __name__ == "__main__":
    pipeline = DataProcessingPipeline("config.yaml")
    results = pipeline.run_pipeline()
    print(f"Processing complete: {results}")
```

This production pipeline includes:
- YAML-based configuration management
- Comprehensive error handling with retries
- Backup functionality for data safety
- Detailed logging with multiple outputs
- Progress tracking and reporting
- Modular design for easy maintenance
- Type hints and documentation

The pipeline is now ready for production use with proper monitoring and error recovery capabilities.

---

*This conversation demonstrates advanced Python data processing techniques with production-ready error handling and configuration management.*