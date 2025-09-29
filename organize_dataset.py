#!/usr/bin/env python3
"""
Dataset Validation and Organization Script
Validates generated samples and organizes them into training files
"""

import json
import os
import argparse
from pathlib import Path
from typing import List, Dict, Tuple, Set
from collections import defaultdict, Counter

class DatasetValidator:
    def __init__(self):
        self.errors = []
        self.warnings = []
        self.stats = defaultdict(int)
    
    def validate_sample(self, sample: Dict, sample_id: str) -> bool:
        """Validate a single sample and return True if valid."""
        is_valid = True
        
        # Check required fields
        required_fields = ['domain', 'mapping', 'NLQs']
        for field in required_fields:
            if field not in sample:
                self.errors.append(f"Sample {sample_id}: Missing required field '{field}'")
                is_valid = False
        
        if not is_valid:
            return False
        
        # Validate mapping structure
        mapping = sample.get('mapping', {})
        if 'properties' not in mapping:
            self.errors.append(f"Sample {sample_id}: Mapping missing 'properties' field")
            is_valid = False
        
        # Validate NLQs structure
        nlqs = sample.get('NLQs', [])
        if not isinstance(nlqs, list) or len(nlqs) == 0:
            self.errors.append(f"Sample {sample_id}: NLQs must be a non-empty list")
            is_valid = False
        else:
            for i, nlq in enumerate(nlqs):
                if not isinstance(nlq, dict):
                    self.errors.append(f"Sample {sample_id}: NLQ {i} must be a dict")
                    is_valid = False
                    continue
                
                if 'NLQ' not in nlq or 'query' not in nlq:
                    self.errors.append(f"Sample {sample_id}: NLQ {i} missing 'NLQ' or 'query' field")
                    is_valid = False
                
                # Check query structure
                query = nlq.get('query', {})
                if not isinstance(query, dict) or 'query' not in query:
                    self.errors.append(f"Sample {sample_id}: NLQ {i} query must have 'query' field")
                    is_valid = False
        
        # Collect statistics
        if is_valid:
            self.stats['valid_samples'] += 1
            self.stats['total_nlqs'] += len(nlqs)
            domain = sample.get('domain', 'unknown')
            self.stats[f'domain_{domain}'] += 1
        else:
            self.stats['invalid_samples'] += 1
        
        return is_valid
    
    def get_summary(self) -> Dict:
        """Get validation summary."""
        return {
            'errors': self.errors,
            'warnings': self.warnings,
            'statistics': dict(self.stats),
            'error_count': len(self.errors),
            'warning_count': len(self.warnings)
        }

def load_samples_from_file(file_path: Path) -> List[Dict]:
    """Load samples from a JSON file."""
    try:
        with open(file_path, 'r') as f:
            content = f.read().strip()
            
            # Handle single JSON object
            if content.startswith('{'):
                return [json.loads(content)]
            
            # Handle JSON array
            elif content.startswith('['):
                data = json.loads(content)
                
                # Check if this is an array of arrays (nested structure)
                samples = []
                for item in data:
                    if isinstance(item, list):
                        # Flatten nested arrays
                        samples.extend(item)
                    elif isinstance(item, dict):
                        samples.append(item)
                return samples
            
            # Handle newline-delimited JSON
            else:
                samples = []
                for line_num, line in enumerate(content.split('\n'), 1):
                    line = line.strip()
                    if line:
                        try:
                            item = json.loads(line)
                            if isinstance(item, list):
                                samples.extend(item)
                            else:
                                samples.append(item)
                        except json.JSONDecodeError as e:
                            print(f"Warning: Could not parse line {line_num} in {file_path}: {e}")
                return samples
                
    except Exception as e:
        print(f"Error loading {file_path}: {e}")
        return []

def organize_dataset(input_dir: Path, output_dir: Path, train_split: float = 0.8) -> Dict:
    """Organize validated samples into train/test splits."""
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Load all samples
    all_samples = []
    validator = DatasetValidator()
    
    print("Loading and validating samples...")
    
    # Find all JSON files
    json_files = list(input_dir.glob("*.json"))
    if not json_files:
        json_files = list(input_dir.glob("**/*.json"))
    
    for file_path in json_files:
        if file_path.name.startswith('.'):
            continue
            
        print(f"Processing {file_path.name}...")
        samples = load_samples_from_file(file_path)
        
        for i, sample in enumerate(samples):
            sample_id = f"{file_path.stem}_{i}"
            if validator.validate_sample(sample, sample_id):
                all_samples.append(sample)
    
    print(f"Loaded {len(all_samples)} valid samples")
    
    if not all_samples:
        print("No valid samples found!")
        return validator.get_summary()
    
    # Shuffle and split
    import random
    random.seed(42)  # For reproducibility
    random.shuffle(all_samples)
    
    split_idx = int(len(all_samples) * train_split)
    train_samples = all_samples[:split_idx]
    test_samples = all_samples[split_idx:]
    
    # Convert to training format (individual NLQ-query pairs)
    def extract_training_pairs(samples: List[Dict]) -> List[Dict]:
        """Extract individual NLQ-query pairs for training."""
        pairs = []
        for sample in samples:
            domain = sample['domain']
            mapping = sample['mapping']
            
            for nlq_obj in sample['NLQs']:
                pair = {
                    'domain': domain,
                    'mapping': mapping,
                    'NLQ': nlq_obj['NLQ'],
                    'query': nlq_obj['query']
                }
                pairs.append(pair)
        return pairs
    
    train_pairs = extract_training_pairs(train_samples)
    test_pairs = extract_training_pairs(test_samples)
    
    # Save datasets
    train_file = output_dir / "train_dataset.json"
    test_file = output_dir / "test_dataset.json"
    train_pairs_file = output_dir / "train_pairs.json"
    test_pairs_file = output_dir / "test_pairs.json"
    
    # Save original format
    with open(train_file, 'w') as f:
        json.dump(train_samples, f, indent=2)
    
    with open(test_file, 'w') as f:
        json.dump(test_samples, f, indent=2)
    
    # Save training pairs format
    with open(train_pairs_file, 'w') as f:
        json.dump(train_pairs, f, indent=2)
    
    with open(test_pairs_file, 'w') as f:
        json.dump(test_pairs, f, indent=2)
    
    # Generate statistics
    domain_stats = Counter()
    query_type_stats = Counter()
    
    for sample in all_samples:
        domain_stats[sample['domain']] += 1
        for nlq_obj in sample['NLQs']:
            query = nlq_obj.get('query', {}).get('query', {})
            if query:
                # Get the top-level query type
                query_types = list(query.keys())
                if query_types:
                    query_type_stats[query_types[0]] += 1
    
    # Create summary
    summary = {
        'total_samples': len(all_samples),
        'total_nlq_pairs': len(train_pairs) + len(test_pairs),
        'train_samples': len(train_samples),
        'test_samples': len(test_samples),
        'train_pairs': len(train_pairs),
        'test_pairs': len(test_pairs),
        'train_split': train_split,
        'domain_distribution': dict(domain_stats),
        'query_type_distribution': dict(query_type_stats),
        'files_created': {
            'train_dataset': str(train_file.name),
            'test_dataset': str(test_file.name),
            'train_pairs': str(train_pairs_file.name),
            'test_pairs': str(test_pairs_file.name)
        }
    }
    
    # Add validation summary
    validation_summary = validator.get_summary()
    summary.update(validation_summary)
    
    # Save summary
    summary_file = output_dir / "dataset_summary.json"
    with open(summary_file, 'w') as f:
        json.dump(summary, f, indent=2)
    
    print(f"\nDataset organization complete!")
    print(f"Total samples: {len(all_samples)}")
    print(f"Training pairs: {len(train_pairs)}")
    print(f"Test pairs: {len(test_pairs)}")
    print(f"Output directory: {output_dir}")
    print(f"Summary saved to: {summary_file}")
    
    if validation_summary['error_count'] > 0:
        print(f"\nWarning: {validation_summary['error_count']} validation errors found")
        print("Check dataset_summary.json for details")
    
    return summary

def main():
    parser = argparse.ArgumentParser(description="Validate and organize generated dataset")
    parser.add_argument("input_dir", help="Directory containing generated JSON files")
    parser.add_argument("--output_dir", default="organized_dataset",
                       help="Output directory for organized dataset")
    parser.add_argument("--train_split", type=float, default=0.8,
                       help="Fraction of data to use for training (default: 0.8)")
    
    args = parser.parse_args()
    
    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)
    
    if not input_dir.exists():
        print(f"Error: Input directory '{input_dir}' does not exist")
        return
    
    try:
        summary = organize_dataset(input_dir, output_dir, args.train_split)
        return summary
    except Exception as e:
        print(f"Error organizing dataset: {e}")
        raise

if __name__ == "__main__":
    main()