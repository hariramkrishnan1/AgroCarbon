-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. Users Table (Farmers & Verifiers)
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email TEXT UNIQUE NOT NULL,
    role TEXT CHECK (role IN ('farmer', 'verifier')) NOT NULL,
    wallet_balance NUMERIC DEFAULT 0.0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 2. Farms Table
CREATE TABLE IF NOT EXISTS farms (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    location_lat NUMERIC,
    location_lon NUMERIC,
    soil_type TEXT,
    crop_type TEXT,
    fertilizer_usage NUMERIC, -- kg
    sustainability_score INT DEFAULT 0,
    is_verified BOOLEAN DEFAULT FALSE,
    potential_credits NUMERIC DEFAULT 0.0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 3. Listings Table (Marketplace)
CREATE TABLE IF NOT EXISTS listings (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    farm_id UUID REFERENCES farms(id) ON DELETE CASCADE,
    credits_available NUMERIC NOT NULL,
    price_per_ton NUMERIC NOT NULL,
    status TEXT CHECK (status IN ('active', 'sold')) DEFAULT 'active',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
