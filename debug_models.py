
import google.generativeai as genai
import toml

try:
    secrets = toml.load(".streamlit/secrets.toml")
    api_key = secrets["gemini"]["api_key"]
    genai.configure(api_key=api_key)
    
    print("--- START MODEL LIST ---")
    for m in genai.list_models():
        print(f"Model: {m.name}")
        print(f"Methods: {m.supported_generation_methods}")
    print("--- END MODEL LIST ---")

except Exception as e:
    print(f"ERROR: {e}")
