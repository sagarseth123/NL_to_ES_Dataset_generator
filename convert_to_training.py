#!/usr/bin/env python3
"""
Convert NL-to-ELK dataset to training format for LLM fine-tuning
"""

import json
import argparse
from pathlib import Path
from typing import List, Dict

def convert_to_training_format(input_file: str, output_file: str, include_domain_context: bool = True):
    """Convert dataset to training format suitable for LLM fine-tuning."""
    
    print(f"Loading data from {input_file}...")
    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    training_pairs = []
    
    for sample in data:
        domain = sample.get('domain', '')
        mapping = sample.get('mapping', {})
        nlq_text = sample.get('NLQ', '').strip()
        query = sample.get('query', {})
        
        if not nlq_text or not query:
            continue
            
        # Create context from mapping (field names and types)
        mapping_context = ""
        if include_domain_context and 'properties' in mapping:
            fields = []
            for field_name, field_config in mapping['properties'].items():
                field_type = field_config.get('type', 'unknown')
                description = field_config.get('description', '')
                if description:
                    fields.append(f"{field_name} ({field_type}): {description}")
                else:
                    fields.append(f"{field_name} ({field_type})")
            
            if fields:
                mapping_context = f"Domain: {domain}\nFields: {', '.join(fields[:5])}\n\n"  # Limit to first 5 fields
        
        # Create input with optional context
        if include_domain_context:
            input_text = f"{mapping_context}Query: {nlq_text}"
        else:
            input_text = nlq_text
        
        # Create output (JSON string)
        output_text = json.dumps(query, separators=(',', ':'))
        
        training_pairs.append({
            "input": input_text,
            "output": output_text
        })
    
    print(f"Created {len(training_pairs)} training pairs")
    
    # Save training format
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(training_pairs, f, indent=2, ensure_ascii=False)
    
    print(f"Saved training data to {output_file}")
    return len(training_pairs)

def create_conversational_format(input_file: str, output_file: str):
    """Convert to conversational format for chat-based training."""
    
    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    conversations = []
    
    for sample in data:
        nlq_text = sample.get('NLQ', '').strip()
        query = sample.get('query', {})
        
        if nlq_text and query:
            conversation = {
                "messages": [
                    {
                        "role": "user",
                        "content": f"Convert this natural language query to Elasticsearch: {nlq_text}"
                    },
                    {
                        "role": "assistant", 
                        "content": json.dumps(query, separators=(',', ':'))
                    }
                ]
            }
            conversations.append(conversation)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(conversations, f, indent=2, ensure_ascii=False)
    
    print(f"Created {len(conversations)} conversational training examples")
    return len(conversations)

def create_instruct_format(input_file: str, output_file: str):
    """Convert to instruction-following format."""
    
    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    instructions = []
    
    system_prompt = "You are an expert at converting natural language queries to Elasticsearch queries. Generate valid Elasticsearch JSON queries based on the natural language input."
    
    for sample in data:
        domain = sample.get('domain', '')
        nlq_text = sample.get('NLQ', '').strip()
        query = sample.get('query', {})
        
        if nlq_text and query:
            instruction = {
                "instruction": f"Convert the following natural language query to an Elasticsearch query for the {domain} domain:",
                "input": nlq_text,
                "output": json.dumps(query, separators=(',', ':')),
                "system": system_prompt
            }
            instructions.append(instruction)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(instructions, f, indent=2, ensure_ascii=False)
    
    print(f"Created {len(instructions)} instruction-following examples")
    return len(instructions)

def main():
    parser = argparse.ArgumentParser(description='Convert NL-to-ELK dataset to training formats')
    parser.add_argument('--input_train', default='final_dataset/train_pairs.json', help='Training data input file')
    parser.add_argument('--input_test', default='final_dataset/test_pairs.json', help='Test data input file')
    parser.add_argument('--output_dir', default='training_data', help='Output directory')
    parser.add_argument('--format', choices=['simple', 'conversational', 'instruct', 'all'], 
                       default='all', help='Output format type')
    parser.add_argument('--include_context', action='store_true', 
                       help='Include domain and field context in input')
    
    args = parser.parse_args()
    
    # Create output directory
    output_path = Path(args.output_dir)
    output_path.mkdir(exist_ok=True)
    
    if args.format in ['simple', 'all']:
        print("\n=== Creating Simple Format ===")
        convert_to_training_format(
            args.input_train, 
            str(output_path / 'train_simple.json'),
            args.include_context
        )
        convert_to_training_format(
            args.input_test,
            str(output_path / 'test_simple.json'), 
            args.include_context
        )
    
    if args.format in ['conversational', 'all']:
        print("\n=== Creating Conversational Format ===")
        create_conversational_format(args.input_train, str(output_path / 'train_chat.json'))
        create_conversational_format(args.input_test, str(output_path / 'test_chat.json'))
    
    if args.format in ['instruct', 'all']:
        print("\n=== Creating Instruction Format ===")
        create_instruct_format(args.input_train, str(output_path / 'train_instruct.json'))
        create_instruct_format(args.input_test, str(output_path / 'test_instruct.json'))
    
    print(f"\n✅ Training data ready in {args.output_dir}/")

if __name__ == '__main__':
    main()