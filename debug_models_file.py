
import google.generativeai as genai
import toml

try:
    secrets = toml.load(".streamlit/secrets.toml")
    api_key = secrets["gemini"]["api_key"]
    genai.configure(api_key=api_key)
    
    with open("models_list_utf8.txt", "w", encoding="utf-8") as f:
        f.write("--- GEMINI MODELS ---\n")
        for m in genai.list_models():
            if 'gemini' in m.name:
                f.write(m.name + "\n")
        f.write("--- END ---\n")

except Exception as e:
    with open("models_list_utf8.txt", "w", encoding="utf-8") as f:
        f.write(f"ERROR: {e}\n")
