#!/bin/bash
# Example script to run large dataset generation
# This demonstrates the complete workflow

echo "=== Large Dataset Generation Workflow ==="
echo ""

# Step 1: Set API Key (you need to do this)
echo "Step 1: Set your Google API Key"
echo "export GOOGLE_API_KEY='your-api-key-here'"
echo "Get your API key from: https://makersuite.google.com/app/apikey"
echo ""

# Check if API key is set
if [[ -z "$GOOGLE_API_KEY" ]]; then
    echo "❌ GOOGLE_API_KEY not set. Please set it and re-run this script."
    exit 1
fi

echo "✅ API key is set"
echo ""

# Step 2: Generate small test batch first
echo "Step 2: Generating test batch (10 samples)..."
python3 generate_large_dataset.py \
    --target_samples 10 \
    --batch_size 5 \
    --num_examples 2 \
    --input_file example.txt

if [ $? -eq 0 ]; then
    echo "✅ Test generation successful!"
else
    echo "❌ Test generation failed. Check your API key and network connection."
    exit 1
fi

echo ""
echo "Step 3: Generate full dataset (10,000 samples)"
echo "This will take approximately 6-8 hours..."
echo ""

# Confirm before starting large generation
read -p "Do you want to proceed with generating 10,000 samples? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Starting large dataset generation..."
    
    # Generate large dataset
    python3 generate_large_dataset.py \
        --target_samples 10000 \
        --batch_size 50 \
        --num_examples 2 \
        --input_file example.txt
    
    if [ $? -eq 0 ]; then
        echo "✅ Large dataset generation completed!"
        
        # Step 4: Organize dataset
        echo ""
        echo "Step 4: Organizing and validating dataset..."
        
        # Find the latest generated dataset directory
        LATEST_DIR=$(ls -td large_dataset/gemini_dataset_* | head -1)
        
        if [ -d "$LATEST_DIR" ]; then
            python3 organize_dataset.py "$LATEST_DIR" --output_dir final_dataset
            
            if [ $? -eq 0 ]; then
                echo "✅ Dataset organization completed!"
                echo ""
                echo "=== Generation Complete! ==="
                echo "Generated dataset location: $LATEST_DIR"
                echo "Organized dataset location: final_dataset/"
                echo ""
                echo "Files created:"
                echo "- final_dataset/train_dataset.json (training samples)"
                echo "- final_dataset/test_dataset.json (test samples)"
                echo "- final_dataset/train_pairs.json (training pairs)"
                echo "- final_dataset/test_pairs.json (test pairs)"
                echo "- final_dataset/dataset_summary.json (statistics)"
                echo ""
                echo "Check dataset_summary.json for quality metrics and statistics."
            else
                echo "❌ Dataset organization failed"
            fi
        else
            echo "❌ Could not find generated dataset directory"
        fi
    else
        echo "❌ Large dataset generation failed"
    fi
else
    echo "Large dataset generation cancelled."
fi

echo ""
echo "=== Workflow Complete ==="