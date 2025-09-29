#!/usr/bin/env python3
"""
Dataset Cleaning Script
Removes incomplete, false, or incorrect data from the generated dataset
"""

import json
import os
import argparse
from pathlib import Path
from typing import List, Dict, Tuple, Set
from collections import defaultdict, Counter
import re

class DatasetCleaner:
    def __init__(self):
        self.errors = []
        self.warnings = []
        self.stats = defaultdict(int)
        self.removed_samples = []
        self.removed_nlqs = []
    
    def validate_elasticsearch_query(self, query: Dict) -> Tuple[bool, str]:
        """Validate if the Elasticsearch query structure is correct."""
        if not isinstance(query, dict):
            return False, "Query must be a dictionary"
        
        # Check for the main query wrapper
        if "query" not in query:
            return False, "Missing main 'query' field"
        
        inner_query = query["query"]
        if not isinstance(inner_query, dict):
            return False, "Query field must be a dictionary"
        
        # Check for valid query types
        valid_query_types = {
            'bool', 'match', 'term', 'terms', 'range', 'exists', 'match_all',
            'multi_match', 'query_string', 'simple_query_string', 'prefix',
            'wildcard', 'regexp', 'fuzzy', 'match_phrase', 'match_phrase_prefix',
            'nested', 'has_child', 'has_parent', 'geo_distance', 'geo_bounding_box',
            'geo_polygon', 'geo_shape', 'more_like_this', 'script', 'function_score',
            'dis_max', 'constant_score', 'boosting'
        }
        
        # Get the query type (should be exactly one key at the top level)
        query_keys = set(inner_query.keys())
        valid_keys = query_keys.intersection(valid_query_types)
        
        if len(valid_keys) == 0:
            return False, f"No valid query type found. Got: {list(query_keys)}"
        
        if len(valid_keys) > 1:
            return False, f"Multiple query types found: {list(valid_keys)}"
        
        return True, "Valid query structure"
    
    def validate_mapping(self, mapping: Dict) -> Tuple[bool, str]:
        """Validate Elasticsearch mapping structure."""
        if not isinstance(mapping, dict):
            return False, "Mapping must be a dictionary"
        
        if "properties" not in mapping:
            return False, "Mapping must have 'properties' field"
        
        properties = mapping["properties"]
        if not isinstance(properties, dict):
            return False, "Properties must be a dictionary"
        
        if len(properties) == 0:
            return False, "Properties cannot be empty"
        
        # Validate each property
        valid_types = {
            'text', 'keyword', 'long', 'integer', 'short', 'byte', 'double',
            'float', 'half_float', 'scaled_float', 'date', 'boolean', 'binary',
            'integer_range', 'float_range', 'long_range', 'double_range',
            'date_range', 'ip', 'completion', 'token_count', 'murmur3',
            'annotated-text', 'percolator', 'join', 'rank_feature', 'rank_features',
            'dense_vector', 'sparse_vector', 'search_as_you_type', 'alias',
            'flattened', 'shape', 'point', 'version', 'wildcard', 'geo_point',
            'geo_shape', 'nested', 'object'
        }
        
        for field_name, field_config in properties.items():
            if not isinstance(field_config, dict):
                return False, f"Field '{field_name}' config must be a dictionary"
            
            if "type" not in field_config:
                return False, f"Field '{field_name}' missing 'type'"
            
            field_type = field_config["type"]
            if field_type not in valid_types:
                return False, f"Field '{field_name}' has invalid type '{field_type}'"
        
        return True, "Valid mapping structure"
    
    def validate_nlq(self, nlq: str) -> Tuple[bool, str]:
        """Validate natural language query."""
        if not isinstance(nlq, str):
            return False, "NLQ must be a string"
        
        nlq = nlq.strip()
        if len(nlq) == 0:
            return False, "NLQ cannot be empty"
        
        if len(nlq) < 5:
            return False, "NLQ too short (minimum 5 characters)"
        
        if len(nlq) > 500:
            return False, "NLQ too long (maximum 500 characters)"
        
        # Check for placeholder text or incomplete queries
        placeholder_patterns = [
            r'\[.*?\]',  # [placeholder]
            r'\{.*?\}',  # {placeholder}
            r'TODO',
            r'FIXME',
            r'XXX',
            r'placeholder',
            r'example',
            r'sample query',
            r'your query here'
        ]
        
        nlq_lower = nlq.lower()
        for pattern in placeholder_patterns:
            if re.search(pattern, nlq_lower):
                return False, f"NLQ contains placeholder text: {nlq[:50]}..."
        
        return True, "Valid NLQ"
    
    def validate_domain(self, domain: str) -> Tuple[bool, str]:
        """Validate domain name."""
        if not isinstance(domain, str):
            return False, "Domain must be a string"
        
        domain = domain.strip()
        if len(domain) == 0:
            return False, "Domain cannot be empty"
        
        if len(domain) < 3:
            return False, "Domain too short"
        
        if len(domain) > 100:
            return False, "Domain too long"
        
        return True, "Valid domain"
    
    def clean_sample(self, sample: Dict, sample_id: str) -> Tuple[bool, Dict, List[str]]:
        """Clean a single sample and return (is_valid, cleaned_sample, issues)."""
        issues = []
        
        # Validate required fields
        required_fields = ['domain', 'mapping', 'NLQs']
        for field in required_fields:
            if field not in sample:
                issues.append(f"Missing required field '{field}'")
                return False, {}, issues
        
        # Validate and clean domain
        domain_valid, domain_msg = self.validate_domain(sample['domain'])
        if not domain_valid:
            issues.append(f"Invalid domain: {domain_msg}")
            return False, {}, issues
        
        # Validate and clean mapping
        mapping_valid, mapping_msg = self.validate_mapping(sample['mapping'])
        if not mapping_valid:
            issues.append(f"Invalid mapping: {mapping_msg}")
            return False, {}, issues
        
        # Validate and clean NLQs
        nlqs = sample.get('NLQs', [])
        if not isinstance(nlqs, list) or len(nlqs) == 0:
            issues.append("NLQs must be a non-empty list")
            return False, {}, issues
        
        cleaned_nlqs = []
        for i, nlq_item in enumerate(nlqs):
            if not isinstance(nlq_item, dict):
                issues.append(f"NLQ {i} must be a dictionary")
                continue
            
            if 'NLQ' not in nlq_item or 'query' not in nlq_item:
                issues.append(f"NLQ {i} missing required fields")
                continue
            
            # Validate NLQ text
            nlq_valid, nlq_msg = self.validate_nlq(nlq_item['NLQ'])
            if not nlq_valid:
                issues.append(f"NLQ {i} invalid: {nlq_msg}")
                continue
            
            # Validate Elasticsearch query
            query_valid, query_msg = self.validate_elasticsearch_query(nlq_item['query'])
            if not query_valid:
                issues.append(f"NLQ {i} query invalid: {query_msg}")
                continue
            
            # If we get here, the NLQ is valid
            cleaned_nlqs.append(nlq_item)
        
        if len(cleaned_nlqs) == 0:
            issues.append("No valid NLQs found")
            return False, {}, issues
        
        # Create cleaned sample
        cleaned_sample = {
            'domain': sample['domain'].strip(),
            'mapping': sample['mapping'],
            'NLQs': cleaned_nlqs
        }
        
        # Add _meta if present
        if '_meta' in sample:
            cleaned_sample['_meta'] = sample['_meta']
        
        self.stats['nlqs_removed'] += len(nlqs) - len(cleaned_nlqs)
        return True, cleaned_sample, issues
    
    def clean_batch_file(self, file_path: str) -> Tuple[List[Dict], int, int]:
        """Clean a batch file and return (cleaned_samples, original_count, removed_count)."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read().strip()
            
            if not content:
                return [], 0, 0
            
            # Parse JSON
            try:
                data = json.loads(content)
            except json.JSONDecodeError as e:
                self.errors.append(f"JSON decode error in {file_path}: {str(e)}")
                return [], 0, 0
            
            # Handle nested arrays (some batches have double-nested structure)
            if isinstance(data, list) and len(data) > 0 and isinstance(data[0], list):
                # Flatten the nested structure
                flattened_data = []
                for sublist in data:
                    if isinstance(sublist, list):
                        flattened_data.extend(sublist)
                    else:
                        flattened_data.append(sublist)
                data = flattened_data
            
            if not isinstance(data, list):
                self.errors.append(f"File {file_path} does not contain a list")
                return [], 0, 0
            
            original_count = len(data)
            cleaned_samples = []
            
            for i, sample in enumerate(data):
                sample_id = f"{Path(file_path).stem}_{i}"
                is_valid, cleaned_sample, issues = self.clean_sample(sample, sample_id)
                
                if is_valid:
                    cleaned_samples.append(cleaned_sample)
                else:
                    self.removed_samples.append({
                        'sample_id': sample_id,
                        'issues': issues,
                        'sample': sample
                    })
                    self.stats['samples_removed'] += 1
            
            removed_count = original_count - len(cleaned_samples)
            return cleaned_samples, original_count, removed_count
            
        except Exception as e:
            self.errors.append(f"Error processing {file_path}: {str(e)}")
            return [], 0, 0
    
    def clean_dataset(self, input_dir: str, output_dir: str) -> Dict:
        """Clean entire dataset and save to output directory."""
        input_path = Path(input_dir)
        output_path = Path(output_dir)
        
        if not input_path.exists():
            raise ValueError(f"Input directory does not exist: {input_dir}")
        
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Process all JSON files
        json_files = list(input_path.glob("*.json"))
        if not json_files:
            raise ValueError(f"No JSON files found in {input_dir}")
        
        print(f"Found {len(json_files)} batch files to clean...")
        
        all_cleaned_samples = []
        total_original = 0
        total_removed = 0
        
        for json_file in sorted(json_files):
            print(f"Cleaning {json_file.name}...")
            cleaned_samples, original_count, removed_count = self.clean_batch_file(str(json_file))
            
            all_cleaned_samples.extend(cleaned_samples)
            total_original += original_count
            total_removed += removed_count
            
            # Save cleaned batch file
            if cleaned_samples:
                output_file = output_path / json_file.name
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(cleaned_samples, f, indent=2, ensure_ascii=False)
        
        # Generate cleaning report
        cleaning_report = {
            'input_directory': str(input_path),
            'output_directory': str(output_path),
            'total_files_processed': len(json_files),
            'original_samples': total_original,
            'cleaned_samples': len(all_cleaned_samples),
            'removed_samples': total_removed,
            'removal_rate': total_removed / total_original if total_original > 0 else 0,
            'nlqs_removed': self.stats.get('nlqs_removed', 0),
            'errors': self.errors,
            'warnings': self.warnings,
            'removed_sample_details': self.removed_samples[:50]  # First 50 for review
        }
        
        # Save cleaning report
        report_file = output_path / 'cleaning_report.json'
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(cleaning_report, f, indent=2, ensure_ascii=False)
        
        print(f"\nCleaning completed!")
        print(f"Original samples: {total_original}")
        print(f"Cleaned samples: {len(all_cleaned_samples)}")
        print(f"Removed samples: {total_removed}")
        print(f"Removal rate: {cleaning_report['removal_rate']:.2%}")
        print(f"Report saved to: {report_file}")
        
        return cleaning_report

def main():
    parser = argparse.ArgumentParser(description='Clean dataset by removing incomplete or incorrect data')
    parser.add_argument('input_dir', help='Input directory containing batch JSON files')
    parser.add_argument('--output_dir', default='cleaned_dataset', help='Output directory for cleaned data')
    
    args = parser.parse_args()
    
    cleaner = DatasetCleaner()
    report = cleaner.clean_dataset(args.input_dir, args.output_dir)
    
    return report

if __name__ == '__main__':
    main()