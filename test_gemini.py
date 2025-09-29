#!/usr/bin/env python3
"""
Test script to debug Gemini API issues
"""
import google.generativeai as genai
import os
import json

def test_gemini_connection():
    """Test basic Gemini API connection and response."""
    api_key = os.getenv("GOOGLE_API_KEY")
    
    if not api_key:
        print("❌ GOOGLE_API_KEY not set")
        return False
    
    print(f"✅ API key is set: {api_key[:10]}...")
    
    try:
        # Configure Gemini
        genai.configure(api_key=api_key)
        
        # Try to list models first
        print("📋 Available models:")
        for model in genai.list_models():
            if 'generateContent' in model.supported_generation_methods:
                print(f"  - {model.name}")
        
        # Test with a simple prompt
        model = genai.GenerativeModel("gemini-1.5-flash")  # Use a more stable model
        
        test_prompt = """Generate a simple JSON object with this structure:
{
  "test": "hello",
  "number": 42
}"""
        
        print("\n🧪 Testing simple generation...")
        response = model.generate_content(test_prompt)
        
        print(f"✅ Response received: {len(response.text)} characters")
        print(f"📝 Response text: {response.text[:200]}...")
        
        # Try to parse as JSON
        try:
            # Clean up response text
            response_text = response.text.strip()
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            
            parsed = json.loads(response_text.strip())
            print(f"✅ JSON parsing successful: {parsed}")
            return True
            
        except json.JSONDecodeError as e:
            print(f"❌ JSON parsing failed: {e}")
            print(f"Raw response: {repr(response.text)}")
            return False
            
    except Exception as e:
        print(f"❌ Gemini API error: {e}")
        return False

if __name__ == "__main__":
    success = test_gemini_connection()
    if success:
        print("\n🎉 Gemini connection test passed!")
    else:
        print("\n💥 Gemini connection test failed!")