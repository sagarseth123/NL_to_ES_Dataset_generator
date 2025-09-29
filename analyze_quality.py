#!/usr/bin/env python3
"""
Quality Analysis Script for NL-to-ELK Dataset
Identifies specific issues with the generated dataset
"""

import json
import re
from collections import defaultdict, Counter
from pathlib import Path

class DatasetQualityAnalyzer:
    def __init__(self):
        self.issues = defaultdict(list)
        self.stats = defaultdict(int)
        
    def analyze_elasticsearch_query(self, query, nlq_text, sample_id):
        """Analyze Elasticsearch query for common issues."""
        
        # Issue 1: Using 'term' query for numeric values on non-keyword fields
        if self._find_term_numeric_issues(query, sample_id):
            self.stats['term_numeric_issues'] += 1
            
        # Issue 2: Incorrect field type usage
        if self._find_field_type_mismatches(query, sample_id):
            self.stats['field_type_mismatches'] += 1
            
        # Issue 3: Missing proper text analysis
        if self._find_text_analysis_issues(query, nlq_text, sample_id):
            self.stats['text_analysis_issues'] += 1
            
        # Issue 4: Inconsistent date handling
        if self._find_date_issues(query, sample_id):
            self.stats['date_issues'] += 1
            
        # Issue 5: Boolean logic problems
        if self._find_boolean_logic_issues(query, sample_id):
            self.stats['boolean_logic_issues'] += 1
    
    def _find_term_numeric_issues(self, query, sample_id):
        """Find cases where 'term' is used for numeric values incorrectly."""
        issues_found = False
        query_str = json.dumps(query)
        
        # Pattern: "term": {"field": numeric_value}
        # This is often wrong for non-keyword numeric fields
        term_numeric_patterns = [
            r'"term":\s*{\s*"price":\s*\d+',
            r'"term":\s*{\s*"salary":\s*\d+',
            r'"term":\s*{\s*"amount":\s*\d+',
            r'"term":\s*{\s*"score":\s*\d+',
            r'"term":\s*{\s*"age":\s*\d+',
            r'"term":\s*{\s*"count":\s*\d+'
        ]
        
        for pattern in term_numeric_patterns:
            if re.search(pattern, query_str):
                self.issues['term_numeric'].append({
                    'sample_id': sample_id,
                    'issue': f'Using term query for numeric field: {pattern}',
                    'query_snippet': re.search(pattern, query_str).group() if re.search(pattern, query_str) else ''
                })
                issues_found = True
        
        return issues_found
    
    def _find_field_type_mismatches(self, query, sample_id):
        """Find field type mismatches between mapping and query usage."""
        issues_found = False
        query_str = json.dumps(query)
        
        # Common mismatches
        mismatches = [
            # Using match on keyword fields
            (r'"match":\s*{\s*"status":', 'keyword field with match query'),
            (r'"match":\s*{\s*"category":', 'keyword field with match query'),
            (r'"match":\s*{\s*"type":', 'keyword field with match query'),
            # Using term on text fields without .keyword
            (r'"term":\s*{\s*"description":', 'text field with term query'),
            (r'"term":\s*{\s*"content":', 'text field with term query'),
            (r'"term":\s*{\s*"message":', 'text field with term query'),
        ]
        
        for pattern, description in mismatches:
            if re.search(pattern, query_str):
                self.issues['field_type_mismatch'].append({
                    'sample_id': sample_id,
                    'issue': description,
                    'pattern': pattern
                })
                issues_found = True
        
        return issues_found
    
    def _find_text_analysis_issues(self, query, nlq_text, sample_id):
        """Find issues with text analysis and search."""
        issues_found = False
        query_str = json.dumps(query)
        
        # Case sensitivity issues
        if 'term' in query_str and any(word.isupper() for word in nlq_text.split()):
            # Using term query with potentially case-sensitive values
            term_matches = re.findall(r'"term":\s*{\s*"[^"]+"\s*:\s*"([^"]+)"', query_str)
            for match in term_matches:
                if match.isupper() or match.islower():
                    self.issues['case_sensitivity'].append({
                        'sample_id': sample_id,
                        'issue': f'Case-sensitive term query: {match}',
                        'nlq': nlq_text[:100]
                    })
                    issues_found = True
        
        return issues_found
    
    def _find_date_issues(self, query, sample_id):
        """Find date handling issues."""
        issues_found = False
        query_str = json.dumps(query)
        
        # Common date issues
        date_issues = [
            # Missing time zone or format specifications
            (r'"gte":\s*"now-\d+[MD]"', 'Date range without proper format'),
            (r'"lte":\s*"now\+\d+[MD]"', 'Date range without proper format'),
            # Inconsistent date formats
            (r'"gte":\s*"\d{4}-\d{2}-\d{2}".*"format"', 'Mixed date formats'),
        ]
        
        for pattern, description in date_issues:
            if re.search(pattern, query_str):
                self.issues['date_handling'].append({
                    'sample_id': sample_id,
                    'issue': description,
                    'pattern': pattern
                })
                issues_found = True
        
        return issues_found
    
    def _find_boolean_logic_issues(self, query, sample_id):
        """Find boolean logic issues."""
        issues_found = False
        query_str = json.dumps(query)
        
        # Check for redundant or conflicting logic
        if query_str.count('"must"') > 1 and '"bool"' in query_str:
            # Nested bool queries that could be simplified
            self.issues['boolean_logic'].append({
                'sample_id': sample_id,
                'issue': 'Multiple nested bool queries - could be simplified',
                'query_snippet': query_str[:200] + '...'
            })
            issues_found = True
        
        return issues_found
    
    def analyze_mapping_quality(self, mapping, domain, sample_id):
        """Analyze mapping quality."""
        if 'properties' not in mapping:
            self.issues['mapping_structure'].append({
                'sample_id': sample_id,
                'issue': 'Missing properties in mapping'
            })
            return
        
        properties = mapping['properties']
        
        # Check for missing descriptions
        missing_descriptions = []
        for field_name, field_config in properties.items():
            if 'description' not in field_config:
                missing_descriptions.append(field_name)
        
        if missing_descriptions:
            self.issues['missing_descriptions'].append({
                'sample_id': sample_id,
                'issue': f'Fields missing descriptions: {missing_descriptions}'
            })
        
        # Check for inconsistent field naming
        field_names = list(properties.keys())
        naming_issues = []
        
        for field_name in field_names:
            # Check for inconsistent naming conventions
            if '_' in field_name and any(f for f in field_names if f.replace('_', '').lower() == field_name.replace('_', '').lower() and f != field_name):
                naming_issues.append(field_name)
        
        if naming_issues:
            self.issues['naming_inconsistency'].append({
                'sample_id': sample_id,
                'issue': f'Inconsistent field naming: {naming_issues}'
            })
    
    def analyze_nlq_quality(self, nlq_text, sample_id):
        """Analyze natural language query quality."""
        
        # Check for placeholder text
        placeholders = ['example', 'sample', 'test', '[', ']', '{', '}']
        if any(placeholder in nlq_text.lower() for placeholder in placeholders):
            self.issues['placeholder_text'].append({
                'sample_id': sample_id,
                'issue': 'NLQ contains placeholder text',
                'nlq': nlq_text
            })
        
        # Check for overly complex queries
        if len(nlq_text.split()) > 25:
            self.issues['overly_complex_nlq'].append({
                'sample_id': sample_id,
                'issue': 'NLQ is very long (>25 words)',
                'nlq': nlq_text[:100] + '...'
            })
        
        # Check for grammatical issues
        if nlq_text.endswith('.') and not nlq_text[0].isupper():
            self.issues['grammar_issues'].append({
                'sample_id': sample_id,
                'issue': 'Grammar issue: sentence doesn\'t start with capital',
                'nlq': nlq_text
            })
    
    def analyze_dataset_file(self, file_path):
        """Analyze entire dataset file."""
        print(f"Analyzing {file_path}...")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        for i, sample in enumerate(data):
            sample_id = f"{Path(file_path).stem}_{i}"
            
            domain = sample.get('domain', '')
            mapping = sample.get('mapping', {})
            nlqs = sample.get('NLQs', [])
            
            # Analyze mapping
            self.analyze_mapping_quality(mapping, domain, sample_id)
            
            # Analyze each NLQ
            for j, nlq_item in enumerate(nlqs):
                nlq_text = nlq_item.get('NLQ', '')
                query = nlq_item.get('query', {})
                
                nlq_sample_id = f"{sample_id}_nlq_{j}"
                
                if nlq_text:
                    self.analyze_nlq_quality(nlq_text, nlq_sample_id)
                
                if query:
                    self.analyze_elasticsearch_query(query, nlq_text, nlq_sample_id)
        
        print(f"Completed analysis of {len(data)} samples")
    
    def generate_report(self):
        """Generate quality analysis report."""
        report = {
            'summary': {
                'total_issues': sum(len(issues) for issues in self.issues.values()),
                'issue_categories': len(self.issues),
                'stats': dict(self.stats)
            },
            'issues_by_category': {}
        }
        
        for category, issues in self.issues.items():
            report['issues_by_category'][category] = {
                'count': len(issues),
                'examples': issues[:5]  # First 5 examples
            }
        
        return report

def main():
    analyzer = DatasetQualityAnalyzer()
    
    # Analyze both train and test datasets
    dataset_files = [
        'final_dataset/train_dataset.json',
        'final_dataset/test_dataset.json'
    ]
    
    for file_path in dataset_files:
        if Path(file_path).exists():
            analyzer.analyze_dataset_file(file_path)
    
    # Generate report
    report = analyzer.generate_report()
    
    # Save report
    with open('dataset_quality_report.json', 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    
    # Print summary
    print("\n" + "="*60)
    print("DATASET QUALITY ANALYSIS REPORT")
    print("="*60)
    print(f"Total Issues Found: {report['summary']['total_issues']}")
    print(f"Issue Categories: {report['summary']['issue_categories']}")
    print("\nIssue Breakdown:")
    
    for category, info in report['issues_by_category'].items():
        print(f"  {category}: {info['count']} issues")
        if info['examples']:
            print(f"    Example: {info['examples'][0]['issue']}")
    
    print(f"\nDetailed report saved to: dataset_quality_report.json")

if __name__ == '__main__':
    main()