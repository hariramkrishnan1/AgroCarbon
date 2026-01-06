import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
import pickle

def train_model():
    print("🌱 Generating dummy data...")
    # Generate dummy data
    np.random.seed(42)
    n_samples = 1000
    
    # Features
    # soil_quality: 1 (Poor) to 10 (Excellent)
    soil_quality = np.random.randint(1, 11, n_samples)
    # fertilizer_usage: kg per hectare
    fertilizer_usage = np.random.uniform(50, 300, n_samples)
    # crop_type_encoded: 0: Wheat, 1: Corn, 2: Soy
    crop_type_encoded = np.random.randint(0, 3, n_samples)
    
    X = pd.DataFrame({
        'soil_quality': soil_quality,
        'fertilizer_usage': fertilizer_usage,
        'crop_type': crop_type_encoded
    })
    
    # Target: Carbon Credits (tCO2e)
    # Formula (Mock): Soil * 2 - Fertilizer * 0.05 + CropBonus + RandomNoise
    # Less fertilizer = more credits. Better soil = more credits.
    crop_bonus = np.where(X['crop_type'] == 2, 5, 0) # Soy adds bonus
    y = (X['soil_quality'] * 2) - (X['fertilizer_usage'] * 0.05) + crop_bonus + np.random.normal(0, 1, n_samples)
    y = np.maximum(y, 0) # No negative credits
    
    print("🧠 Training RandomForestRegressor...")
    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(X, y)
    
    print("💾 Saving model to model.pkl...")
    with open('model.pkl', 'wb') as f:
        pickle.dump(model, f)
        
    print("✅ Model trained and saved successfully!")

if __name__ == "__main__":
    train_model()
