import google.generativeai as genai
from generate_prompt import generate_prompt
import os
import json
import argparse
import time
import random
from typing import List, Dict, Optional
from tqdm import tqdm

# Configuration
DEFAULT_MODEL = "gemini-2.5-pro"  # Using Gemini 2.5 Pro for highest quality
API_KEY = os.getenv("GOOGLE_API_KEY")  # Set this environment variable

class GeminiDataGenerator:
    def __init__(self, api_key: str, model_name: str = DEFAULT_MODEL):
        """Initialize the Gemini data generator."""
        if not api_key:
            raise ValueError("GOOGLE_API_KEY environment variable is required")
        
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model_name)
        self.generation_config = genai.types.GenerationConfig(
            temperature=1.2,
            top_p=0.95,
            top_k=100,
            max_output_tokens=8192,
        )
    
    def generate_sample(self, prompt: str, max_retries: int = 3) -> Optional[Dict]:
        """Generate a single sample using Gemini."""
        for attempt in range(max_retries):
            try:
                response = self.model.generate_content(
                    prompt,
                    generation_config=self.generation_config
                )
                
                # Check if response is valid
                if not response or not response.text:
                    print(f"Empty response on attempt {attempt + 1}")
                    if attempt == max_retries - 1:
                        return None
                    continue
                
                # Extract JSON from response
                response_text = response.text.strip()
                
                # Log the raw response for debugging
                if not response_text:
                    print(f"Empty response text on attempt {attempt + 1}")
                    if attempt == max_retries - 1:
                        return None
                    continue
                
                # Remove markdown code blocks if present
                if response_text.startswith("```json"):
                    response_text = response_text[7:]
                elif response_text.startswith("```"):
                    response_text = response_text[3:]
                if response_text.endswith("```"):
                    response_text = response_text[:-3]
                
                # Parse JSON
                cleaned_text = response_text.strip()
                if not cleaned_text:
                    print(f"Empty cleaned text on attempt {attempt + 1}")
                    if attempt == max_retries - 1:
                        return None
                    continue
                    
                data = json.loads(cleaned_text)
                return data
                
            except json.JSONDecodeError as e:
                print(f"JSON decode error on attempt {attempt + 1}: {e}")
                print(f"Response text length: {len(response_text) if 'response_text' in locals() else 'N/A'}")
                if 'response_text' in locals() and response_text:
                    print(f"First 200 chars: {repr(response_text[:200])}")
                if attempt == max_retries - 1:
                    print(f"Failed to parse JSON after {max_retries} attempts")
                    return None
                
            except Exception as e:
                print(f"Error on attempt {attempt + 1}: {e}")
                print(f"Exception type: {type(e).__name__}")
                if hasattr(e, 'response'):
                    print(f"Response: {e.response}")
                if attempt == max_retries - 1:
                    print(f"Failed to generate sample after {max_retries} attempts")
                    return None
                
                # Wait before retry with exponential backoff
                wait_time = (2 ** attempt) + random.uniform(0, 1)
                print(f"Waiting {wait_time:.1f}s before retry...")
                time.sleep(wait_time)
        
        return None
    
    def generate_batch(self, in_file: str, num_samples: int, num_examples: int, 
                      output_file: Optional[str] = None, delay_range: tuple = (1, 3)) -> List[Dict]:
        """Generate a batch of samples with rate limiting."""
        results = []
        
        print(f"Generating {num_samples} samples using Gemini...")
        
        for i in tqdm(range(num_samples), desc="Generating samples"):
            # Generate prompt for this sample
            prompt = generate_prompt(in_file, num_examples)
            
            # Generate sample
            sample = self.generate_sample(prompt)
            
            if sample:
                results.append(sample)
                
                # Save individual sample if output file specified
                if output_file:
                    with open(output_file, 'a') as f:
                        f.write(json.dumps(sample, indent=2) + '\n')
                
                print(f"Generated sample {i + 1}/{num_samples}")
            else:
                print(f"Failed to generate sample {i + 1}/{num_samples}")
            
            # Rate limiting - add delay between requests
            if i < num_samples - 1:  # Don't delay after the last request
                delay = random.uniform(delay_range[0], delay_range[1])
                time.sleep(delay)
        
        return results

def save_results(results: List[Dict], output_file: str):
    """Save all results to a JSON file."""
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2)
    print(f"Saved {len(results)} samples to {output_file}")

def main():
    parser = argparse.ArgumentParser(description="Generate synthetic data using Google Gemini")
    parser.add_argument("in_file", help="The JSON file containing the high quality data for synthetic data generation")
    parser.add_argument("--out_file", help="The output file to save the synthetic data")
    parser.add_argument("--num_samples", type=int, default=1, help="Number of JSON objects to generate")
    parser.add_argument("--num_examples", type=int, default=1, help="Number of examples to use for each synthetic data sample")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="Gemini model to use")
    parser.add_argument("--batch_size", type=int, default=100, help="Batch size for generating samples")
    parser.add_argument("--delay_min", type=float, default=1.0, help="Minimum delay between requests (seconds)")
    parser.add_argument("--delay_max", type=float, default=3.0, help="Maximum delay between requests (seconds)")
    
    args = parser.parse_args()
    
    # Check for API key
    if not API_KEY:
        print("Error: GOOGLE_API_KEY environment variable is required")
        print("Please set your Google API key: export GOOGLE_API_KEY='your-api-key-here'")
        return
    
    # Initialize generator
    try:
        generator = GeminiDataGenerator(API_KEY, args.model)
    except Exception as e:
        print(f"Error initializing Gemini generator: {e}")
        return
    
    # Generate data in batches
    all_results = []
    delay_range = (args.delay_min, args.delay_max)
    
    if args.num_samples <= args.batch_size:
        # Single batch
        results = generator.generate_batch(
            args.in_file, 
            args.num_samples, 
            args.num_examples,
            delay_range=delay_range
        )
        all_results.extend(results)
    else:
        # Multiple batches
        num_batches = (args.num_samples + args.batch_size - 1) // args.batch_size
        
        for batch_num in range(num_batches):
            start_idx = batch_num * args.batch_size
            end_idx = min(start_idx + args.batch_size, args.num_samples)
            batch_size = end_idx - start_idx
            
            print(f"\nProcessing batch {batch_num + 1}/{num_batches} ({batch_size} samples)")
            
            results = generator.generate_batch(
                args.in_file, 
                batch_size, 
                args.num_examples,
                delay_range=delay_range
            )
            all_results.extend(results)
            
            # Longer delay between batches
            if batch_num < num_batches - 1:
                print("Waiting between batches...")
                time.sleep(10)
    
    # Save all results
    if args.out_file:
        save_results(all_results, args.out_file)
    else:
        # Print results to stdout
        for result in all_results:
            print(json.dumps(result, indent=2))
    
    print(f"\nGeneration complete! Successfully generated {len(all_results)} out of {args.num_samples} requested samples.")

if __name__ == "__main__":
    main()