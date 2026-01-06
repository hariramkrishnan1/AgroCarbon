
import google.generativeai as genai
import toml

try:
    secrets = toml.load(".streamlit/secrets.toml")
    api_key = secrets["gemini"]["api_key"]
    genai.configure(api_key=api_key)
    
    print("--- GEMINI MODELS ---")
    for m in genai.list_models():
        if 'gemini' in m.name:
            print(m.name)
    print("--- END ---")

except Exception as e:
    print(f"ERROR: {e}")
