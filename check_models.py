
import google.generativeai as genai
import os
from dotenv import load_dotenv
import streamlit as st

# Try to load from secrets.toml style for local testing if needed, but for this script simpler is better
# accessing the key directly since I know it from the previous turn or I can just read the secrets file.

# Reading the key from the file I just wrote to in the previous turn
import toml
try:
    secrets = toml.load(".streamlit/secrets.toml")
    api_key = secrets["gemini"]["api_key"]
    genai.configure(api_key=api_key)

    print("Listing available models:")
    for m in genai.list_models():
        if 'generateContent' in m.supported_generation_methods:
            print(m.name)
except Exception as e:
    print(f"Error: {e}")
