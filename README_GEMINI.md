# Large Dataset Generation for NL to Elasticsearch Queries

This directory contains scripts for generating large datasets (10K+ samples) of Natural Language to Elasticsearch query pairs using Google's Gemini 2.5 Pro model.

## New Features (Gemini Integration)

- **Google Gemini 2.5 Pro Integration**: Replaced Ollama with Google's state-of-the-art Gemini model
- **Batch Processing**: Efficient generation of large datasets with proper rate limiting
- **Error Handling**: Robust error recovery and retry mechanisms
- **Dataset Organization**: Automatic validation and organization into training/test splits
- **Progress Tracking**: Real-time progress updates and time estimation
- **Quality Validation**: Comprehensive data validation and statistics

## Quick Start

### 1. Setup Environment

```bash
# Run the setup script
./setup.sh

# Or manually:
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Set Google API Key

Get your API key from [Google AI Studio](https://makersuite.google.com/app/apikey) and set it:

```bash
export GOOGLE_API_KEY='your-api-key-here'
```

### 3. Generate Large Dataset (10K+ samples)

```bash
# Generate 10,000 samples (recommended)
python3 generate_large_dataset.py --target_samples 10000

# Or customize parameters
python3 generate_large_dataset.py \
    --target_samples 15000 \
    --batch_size 25 \
    --num_examples 3 \
    --input_file example.txt
```

### 4. Organize and Validate Dataset

```bash
# Organize the generated dataset
python3 organize_dataset.py large_dataset/gemini_dataset_*

# This creates:
# - organized_dataset/train_dataset.json (training samples)
# - organized_dataset/test_dataset.json (test samples)  
# - organized_dataset/train_pairs.json (individual NLQ-query pairs)
# - organized_dataset/test_pairs.json (individual test pairs)
# - organized_dataset/dataset_summary.json (statistics and validation)
```

## Script Details

### generate_large_dataset.py

Main script for generating large datasets with the following features:

- **Batch Processing**: Generates samples in configurable batches (default: 50 per batch)
- **Rate Limiting**: Automatic delays between requests to respect API limits
- **Progress Tracking**: Real-time progress updates with time estimates
- **Error Recovery**: Continues generation even if individual batches fail
- **Output Organization**: Creates timestamped directories with batch files

**Parameters:**
- `--target_samples`: Number of samples to generate (default: 10000)
- `--batch_size`: Samples per batch (default: 50, recommended: 25-100)
- `--num_examples`: Examples to include in each prompt (default: 2)
- `--model`: Gemini model to use (default: gemini-2.0-flash-exp)

**Estimated Generation Time:**
- 1,000 samples: ~1 hour
- 10,000 samples: ~6-8 hours
- 25,000 samples: ~15-20 hours

### generate_synthetic_data_gemini.py

Core data generation script using Gemini API:

- **Model Integration**: Direct integration with Google's Gemini 2.5 Pro
- **JSON Parsing**: Robust parsing of model outputs with error handling
- **Retry Logic**: Automatic retries for failed requests with exponential backoff
- **Flexible Configuration**: Configurable temperature, top_p, and other parameters

### organize_dataset.py

Dataset validation and organization script:

- **Data Validation**: Validates JSON structure, required fields, and query formats
- **Train/Test Split**: Automatically splits data (default: 80/20)
- **Format Conversion**: Creates both grouped samples and individual training pairs
- **Statistics**: Generates comprehensive statistics about domains, query types, etc.
- **Quality Metrics**: Reports validation errors and data quality metrics

## Generated Dataset Structure

### Individual Sample Format
```json
{
  "domain": "E-commerce Analytics",
  "mapping": {
    "properties": {
      "product_id": {"type": "keyword"},
      "price": {"type": "double"},
      "category": {"type": "keyword"},
      "timestamp": {"type": "date"}
    },
    "_meta": "E-commerce Analytics"
  },
  "NLQs": [
    {
      "NLQ": "Find products with price greater than $100",
      "query": {
        "query": {
          "range": {
            "price": {"gt": 100}
          }
        }
      }
    }
  ]
}
```

### Training Pair Format
```json
{
  "domain": "E-commerce Analytics",
  "mapping": {...},
  "NLQ": "Find products with price greater than $100",
  "query": {
    "query": {
      "range": {
        "price": {"gt": 100}
      }
    }
  }
}
```

## Dataset Quality

The generated dataset includes diverse:

- **Domains**: E-commerce, healthcare, finance, IoT, social media, etc.
- **Query Types**: Match, range, bool, aggregations, nested queries, etc.
- **Complexity Levels**: Simple field matches to complex nested boolean queries
- **Field Types**: Text, keyword, numeric, date, boolean, nested objects

## Cost Estimation

Approximate costs for Google Gemini API (prices may vary):

- **1,000 samples**: ~$2-5
- **10,000 samples**: ~$20-50  
- **25,000 samples**: ~$50-125

*Note: Costs depend on prompt length, response length, and current API pricing*

## Rate Limiting and Best Practices

- **Batch Size**: Use 25-100 samples per batch for optimal performance
- **Delays**: 2-4 seconds between requests, 15 seconds between batches
- **Monitoring**: Check generation_summary.json for success rates and errors
- **API Quotas**: Monitor your Google Cloud quota usage

## Troubleshooting

### Common Issues

1. **API Key Issues**
   ```bash
   # Check if API key is set
   echo $GOOGLE_API_KEY
   # Re-export if needed
   export GOOGLE_API_KEY='your-key-here'
   ```

2. **JSON Parsing Errors**
   - Usually caused by model output formatting
   - Check batch files for malformed JSON
   - Retry failed batches with lower temperature

3. **Rate Limiting**
   - Increase delays between requests
   - Reduce batch size
   - Check Google Cloud quota limits

4. **Memory Issues**
   - Use smaller batch sizes
   - Process dataset in chunks
   - Monitor system memory usage

### Validation Errors

Check `dataset_summary.json` for validation details:
- Missing required fields
- Malformed query structures  
- Invalid JSON syntax
- Empty or invalid NLQ lists

## Advanced Usage

### Custom Prompts

Modify `template.txt` to customize the generation prompts:
- Add domain-specific instructions
- Include additional context
- Specify query complexity requirements

### Model Configuration

Adjust generation parameters in `generate_synthetic_data_gemini.py`:
- `temperature`: Controls randomness (1.0-1.5 recommended)
- `top_p`: Controls diversity (0.9-0.95 recommended)
- `max_output_tokens`: Maximum response length

### Batch Processing

For very large datasets (50K+ samples):
1. Generate in smaller chunks (5K-10K each)
2. Combine using `organize_dataset.py`
3. Monitor API usage and costs
4. Use multiple API keys if needed

## Integration with Original Pipeline

The new scripts are designed to work alongside the existing codebase:

- **Backward Compatibility**: Original Ollama scripts remain functional
- **Same Data Format**: Outputs match existing training data structure
- **Validation Tools**: Use existing `validate_data.py` for additional checks
- **Merge Capability**: Combine with existing datasets using `merge_data.py`

## Next Steps

After generating your dataset:

1. **Validate Quality**: Review `dataset_summary.json` for quality metrics
2. **Split Data**: Use organized train/test splits for model training
3. **Fine-tune Model**: Use training pairs with your preferred ML framework
4. **Evaluate Performance**: Test on held-out test set
5. **Iterate**: Generate additional samples for underrepresented domains/queries

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Review generated summary files for error details
3. Ensure API key and quotas are properly configured
4. Verify input files follow the expected format