# Quick Start Guide: Generate 10K+ NL to Elasticsearch Queries with Gemini

## Prerequisites
1. Get Google API key from [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Set environment variable: `export GOOGLE_API_KEY='your-api-key-here'`

## Quick Commands

### Setup (one-time)
```bash
./setup.sh
```

### Generate 10,000 samples
```bash
# Quick generation (6-8 hours)
python3 generate_large_dataset.py --target_samples 10000

# Or use the guided workflow
./run_generation.sh
```

### Organize dataset
```bash
python3 organize_dataset.py large_dataset/gemini_dataset_*
```

## What You Get

After completion, you'll have:

- **10,000+ NL to Elasticsearch query pairs**
- **Organized train/test splits (80/20)**
- **Comprehensive validation and statistics**
- **Multiple output formats** (grouped samples, individual pairs)

### Output Files
```
organized_dataset/
├── train_dataset.json      # Training samples (grouped by domain)
├── test_dataset.json       # Test samples (grouped by domain)  
├── train_pairs.json        # Individual training pairs
├── test_pairs.json         # Individual test pairs
└── dataset_summary.json    # Statistics and validation report
```

## Estimated Costs & Time

| Samples | Time | Cost (USD) |
|---------|------|------------|
| 1,000   | 1 hour | $2-5 |
| 10,000  | 6-8 hours | $20-50 |
| 25,000  | 15-20 hours | $50-125 |

*Costs are approximate and depend on current Google API pricing*

## Sample Output Format

```json
{
  "domain": "E-commerce Analytics",
  "mapping": {
    "properties": {
      "product_id": {"type": "keyword"},
      "price": {"type": "double"},
      "category": {"type": "keyword"}
    }
  },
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

## Troubleshooting

### Common Issues
1. **API Key**: Ensure `GOOGLE_API_KEY` is set correctly
2. **Rate Limits**: Script includes automatic rate limiting
3. **JSON Errors**: Check batch files for malformed responses
4. **Memory**: Use smaller batch sizes if needed

### Success Rate
- Expected: 85-95% success rate
- Failed samples are automatically retried
- Check `dataset_summary.json` for detailed statistics

## Next Steps

1. **Review Quality**: Check `dataset_summary.json` for validation results
2. **Fine-tune Model**: Use training pairs with your ML framework
3. **Evaluate**: Test model performance on test set
4. **Scale**: Generate additional samples for specific domains if needed