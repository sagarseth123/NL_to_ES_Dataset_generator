# 🚀 Running with Gemini 2.5 Pro Model

## **Updated Instructions for Gemini 2.5 Pro**

The system has been updated to use **Gemini 2.5 Pro** by default for the highest quality results.

### **Quick Commands**

```bash
# 1. Setup environment
source venv/bin/activate
export GOOGLE_API_KEY='your-api-key-here'

# 2. Generate with Gemini 2.5 Pro (now default)
python3 generate_large_dataset.py --target_samples 10000

# 3. Or explicitly specify Gemini 2.5 Pro
python3 generate_large_dataset.py \
    --target_samples 10000 \
    --model "gemini-2.5-pro" \
    --batch_size 10 \
    --delay_min 5 \
    --delay_max 10
```

### **Important: API Quota Considerations**

**Gemini 2.5 Pro** has stricter rate limits on the free tier:
- **Free Tier**: 2 requests per minute
- **Paid Tier**: Higher limits (check your Google Cloud billing)

### **Recommended Settings for Gemini 2.5 Pro**

```bash
# For FREE TIER users (slower but works)
python3 generate_large_dataset.py \
    --target_samples 1000 \
    --model "gemini-2.5-pro" \
    --batch_size 5 \
    --delay_min 35 \
    --delay_max 40

# For PAID TIER users (faster)
python3 generate_large_dataset.py \
    --target_samples 10000 \
    --model "gemini-2.5-pro" \
    --batch_size 25 \
    --delay_min 3 \
    --delay_max 5
```

### **Alternative: Use Gemini 2.5 Flash**

For faster generation with excellent quality:

```bash
python3 generate_large_dataset.py \
    --target_samples 10000 \
    --model "gemini-2.5-flash" \
    --batch_size 50
```

### **Model Comparison**

| Model | Quality | Speed | Free Tier Limit | Cost |
|-------|---------|-------|----------------|------|
| `gemini-2.5-pro` | **Highest** | Slower | 2/min | Higher |
| `gemini-2.5-flash` | **Very High** | Fast | 15/min | Lower |
| `gemini-1.5-pro` | High | Medium | 2/min | Medium |
| `gemini-1.5-flash` | Good | **Fastest** | 15/min | **Lowest** |

### **Recommendation**

- **For maximum quality**: Use `gemini-2.5-pro` with longer delays
- **For balanced quality/speed**: Use `gemini-2.5-flash` (recommended)
- **For testing**: Use `gemini-1.5-flash`

### **Complete Workflow with Gemini 2.5 Pro**

```bash
# 1. Setup
source venv/bin/activate
export GOOGLE_API_KEY='your-api-key-here'

# 2. Test with small sample
python3 generate_synthetic_data_gemini.py backup/train2.json \
    --num_samples 1 \
    --model "gemini-2.5-pro"

# 3. Generate full dataset (adjust based on your tier)
python3 generate_large_dataset.py \
    --target_samples 5000 \
    --model "gemini-2.5-pro" \
    --batch_size 10 \
    --delay_min 35 \
    --delay_max 40

# 4. Organize results
python3 organize_dataset.py large_dataset/gemini_dataset_*
```

The system is now configured to use **Gemini 2.5 Pro** by default for the highest quality NL to Elasticsearch query generation!