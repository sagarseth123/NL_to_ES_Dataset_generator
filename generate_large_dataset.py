#!/usr/bin/env python3
"""
Large Dataset Generator for NL to Elasticsearch Queries
Generates 10K+ training samples using Google Gemini 2.5 Pro
"""

import os
import json
import argparse
import time
from datetime import datetime
from pathlib import Path
from generate_synthetic_data_gemini import GeminiDataGenerator, save_results

def create_output_directory(base_dir: str = "large_dataset") -> Path:
    """Create timestamped output directory."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = Path(base_dir) / f"gemini_dataset_{timestamp}"
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir

def generate_large_dataset(
    input_file: str,
    target_samples: int = 10000,
    batch_size: int = 50,
    num_examples: int = 2,
    model_name: str = "gemini-2.5-pro"
):
    """Generate a large dataset with proper organization and error handling."""
    
    # Verify API key
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("GOOGLE_API_KEY environment variable is required")
    
    # Create output directory
    output_dir = create_output_directory()
    print(f"Output directory: {output_dir}")
    
    # Initialize generator
    generator = GeminiDataGenerator(api_key, model_name)
    
    # Calculate batches
    num_batches = (target_samples + batch_size - 1) // batch_size
    
    print(f"Starting generation of {target_samples} samples...")
    print(f"Using {num_batches} batches of size {batch_size}")
    print(f"Model: {model_name}")
    print(f"Examples per prompt: {num_examples}")
    
    all_results = []
    batch_files = []
    
    # Progress tracking
    start_time = time.time()
    successful_samples = 0
    
    for batch_num in range(num_batches):
        start_idx = batch_num * batch_size
        end_idx = min(start_idx + batch_size, target_samples)
        current_batch_size = end_idx - start_idx
        
        print(f"\n{'='*60}")
        print(f"Batch {batch_num + 1}/{num_batches}")
        print(f"Samples {start_idx + 1}-{end_idx} ({current_batch_size} samples)")
        print(f"{'='*60}")
        
        # Generate batch
        batch_start_time = time.time()
        batch_file = output_dir / f"batch_{batch_num + 1:03d}.json"
        
        try:
            batch_results = generator.generate_batch(
                input_file,
                current_batch_size,
                num_examples,
                delay_range=(2, 4)  # Conservative rate limiting
            )
            
            # Save batch results
            if batch_results:
                save_results(batch_results, str(batch_file))
                batch_files.append(batch_file)
                all_results.extend(batch_results)
                successful_samples += len(batch_results)
                
                print(f"Batch {batch_num + 1} completed: {len(batch_results)} samples")
            else:
                print(f"Batch {batch_num + 1} failed: no samples generated")
                
        except Exception as e:
            print(f"Error in batch {batch_num + 1}: {e}")
            continue
        
        # Progress update
        batch_time = time.time() - batch_start_time
        elapsed_time = time.time() - start_time
        avg_time_per_sample = elapsed_time / max(successful_samples, 1)
        remaining_samples = target_samples - successful_samples
        estimated_remaining_time = avg_time_per_sample * remaining_samples
        
        print(f"Batch time: {batch_time:.1f}s")
        print(f"Progress: {successful_samples}/{target_samples} ({successful_samples/target_samples*100:.1f}%)")
        print(f"Estimated time remaining: {estimated_remaining_time/60:.1f} minutes")
        
        # Inter-batch delay for rate limiting
        if batch_num < num_batches - 1:
            print("Waiting between batches...")
            time.sleep(15)  # 15 second delay between batches
    
    # Save combined results
    final_file = output_dir / "complete_dataset.json"
    if all_results:
        save_results(all_results, str(final_file))
    
    # Generate summary
    summary = {
        "generation_info": {
            "timestamp": datetime.now().isoformat(),
            "model_used": model_name,
            "target_samples": target_samples,
            "successful_samples": successful_samples,
            "success_rate": successful_samples / target_samples * 100,
            "total_time_minutes": (time.time() - start_time) / 60,
            "examples_per_prompt": num_examples,
            "batch_size": batch_size,
            "num_batches": num_batches
        },
        "files_generated": {
            "batch_files": [str(f.name) for f in batch_files],
            "final_dataset": str(final_file.name) if all_results else None
        },
        "statistics": {
            "avg_samples_per_batch": successful_samples / max(len(batch_files), 1),
            "avg_time_per_sample": (time.time() - start_time) / max(successful_samples, 1)
        }
    }
    
    summary_file = output_dir / "generation_summary.json"
    with open(summary_file, 'w') as f:
        json.dump(summary, f, indent=2)
    
    print(f"\n{'='*60}")
    print("GENERATION COMPLETE")
    print(f"{'='*60}")
    print(f"Target samples: {target_samples}")
    print(f"Successful samples: {successful_samples}")
    print(f"Success rate: {successful_samples/target_samples*100:.1f}%")
    print(f"Total time: {(time.time() - start_time)/60:.1f} minutes")
    print(f"Output directory: {output_dir}")
    print(f"Final dataset: {final_file}")
    print(f"Summary: {summary_file}")
    
    return output_dir, successful_samples

def main():
    parser = argparse.ArgumentParser(description="Generate large dataset for NL to Elasticsearch queries")
    parser.add_argument("--input_file", default="backup/train2.json", 
                       help="Input file with example data (default: backup/train2.json)")
    parser.add_argument("--target_samples", type=int, default=10000,
                       help="Target number of samples to generate (default: 10000)")
    parser.add_argument("--batch_size", type=int, default=50,
                       help="Number of samples per batch (default: 50)")
    parser.add_argument("--num_examples", type=int, default=2,
                       help="Number of examples to include in each prompt (default: 2)")
    parser.add_argument("--model", default="gemini-2.5-pro",
                       help="Gemini model to use")
    
    args = parser.parse_args()
    
    # Verify input file exists
    if not os.path.exists(args.input_file):
        print(f"Error: Input file '{args.input_file}' not found")
        return
    
    # Check API key
    if not os.getenv("GOOGLE_API_KEY"):
        print("Error: GOOGLE_API_KEY environment variable is required")
        print("Please set your Google API key: export GOOGLE_API_KEY='your-api-key-here'")
        return
    
    try:
        output_dir, successful_samples = generate_large_dataset(
            args.input_file,
            args.target_samples,
            args.batch_size,
            args.num_examples,
            args.model
        )
        
        print(f"\nDataset generation completed successfully!")
        print(f"Generated {successful_samples} samples in {output_dir}")
        
    except Exception as e:
        print(f"Error during dataset generation: {e}")
        raise

if __name__ == "__main__":
    main()