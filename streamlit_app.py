import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import pickle
import os
from supabase import create_client, Client
import google.generativeai as genai
import time

# --- CONFIG & STYLE ---
st.set_page_config(
    page_title="AgroCarbon | Enterprise",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Enterprise Design System
st.markdown("""
    <style>
    /* RESET & BASICS */
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
        color: #0F172A; /* Slate 900 */
        background-color: #F8FAFC; /* Slate 50 */
    }
    
    /* APP CONTAINER */
    .stApp {
        background-color: #F8FAFC;
    }
    
    /* SIDEBAR STYLING */
    section[data-testid="stSidebar"] {
        background-color: #FFFFFF;
        border-right: 1px solid #E2E8F0;
        box-shadow: none;
    }
    section[data-testid="stSidebar"] h1 {
        color: #0F172A;
        font-size: 1.25rem;
        padding-top: 1rem;
    }
    
    /* HEADERS */
    h1 {
        font-weight: 700;
        color: #0F172A;
        letter-spacing: -0.025em;
        font-size: 2.25rem;
        margin-bottom: 2rem;
    }
    h2, h3 {
        font-weight: 600;
        color: #334155; /* Slate 700 */
        letter-spacing: -0.015em;
    }
    
    /* CARDS & CONTAINERS */
    .css-1r6slb0, .css-12oz5g7 { /* Streamlit generic containers */
        background-color: transparent;
    }
    
    div[data-testid="metric-container"] {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        padding: 1.5rem;
        border-radius: 12px;
        box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.05);
        transition: all 0.2s ease;
    }
    div[data-testid="metric-container"]:hover {
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
        border-color: #CBD5E1;
    }
    div[data-testid="metric-container"] label {
        color: #64748B; /* Slate 500 */
        font-size: 0.875rem;
        font-weight: 500;
    }
    div[data-testid="stMetricValue"] {
        color: #0F172A;
        font-weight: 700;
        font-size: 1.875rem;
    }
    
    /* BUTTONS */
    .stButton>button {
        background-color: #15803D; /* Green 700 */
        color: white;
        border: 1px solid #15803D;
        border-radius: 6px;
        padding: 0.625rem 1.25rem;
        font-weight: 500;
        font-size: 0.875rem;
        box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
        transition: all 0.15s ease-in-out;
        width: auto;
    }
    .stButton>button:hover {
        background-color: #166534; /* Green 800 */
        border-color: #166534;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
    }
    .stButton>button:active {
        transform: translateY(1px);
    }
    
    /* INPUTS */
    .stTextInput input, .stNumberInput input, .stSelectbox div[data-baseweb="select"] {
        border-color: #E2E8F0;
        border-radius: 6px;
        color: #0F172A;
        background-color: #FFFFFF;
    }
    .stTextInput input:focus, .stNumberInput input:focus {
        border-color: #15803D;
        box-shadow: 0 0 0 1px #15803D;
    }
    
    /* TABS */
    .stTabs [data-baseweb="tab-list"] {
        gap: 1.5rem;
        border-bottom: 2px solid #E2E8F0;
        padding-bottom: 0px;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: transparent;
        border: none;
        color: #64748B;
        font-weight: 500;
        padding-bottom: 0.75rem;
    }
    .stTabs [aria-selected="true"] {
        color: #15803D;
        font-weight: 600;
        border-bottom: 2px solid #15803D;
    }
    
    /* CUSTOM CLASSES */
    .market-card {
        background: white;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 1.5rem;
        height: 100%;
        display: flex;
        flex-direction: column;
    }
    .market-header {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        margin-bottom: 1rem;
    }
    .badge {
        background: #DCFCE7;
        color: #166534;
        padding: 0.125rem 0.625rem;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .price-tag {
        font-feature-settings: "tnum";
        font-variant-numeric: tabular-nums;
    }
    
    </style>
""", unsafe_allow_html=True)

# --- 2. INITIALIZATION (DB & AI) ---
@st.cache_resource
def init_supabase():
    try:
        url = st.secrets["supabase"]["url"]
        key = st.secrets["supabase"]["key"]
        if "YOUR_" in url: # Check if default
            return None
        return create_client(url, key)
    except Exception as e:
        return None

supabase = init_supabase()

def ensure_user_exists():
    """Ensure the static demo user exists in the DB to satisfy FK constraints."""
    if not supabase: return
    
    user_id = st.session_state.get('user_id')
    if not user_id: return

    try:
        # Check if user exists
        res = supabase.table("users").select("id").eq("id", user_id).execute()
        if not res.data:
            # Create user if not exists
            user_data = {
                "id": user_id,
                "email": "demo@agrocarbon.com",
                "role": "farmer",
                "wallet_balance": 1000.0
            }
            supabase.table("users").insert(user_data).execute()
            print(f"Created demo user: {user_id}")
    except Exception as e:
        print(f"User Init Error: {e}")

# Call init immediately if session state is ready (or call it inside pages where needed)
if 'user_id' in st.session_state:
    ensure_user_exists()

@st.cache_resource
def init_gemini():
    try:
        api_key = st.secrets["gemini"]["api_key"]
        if "YOUR_" in api_key:
            return None
        genai.configure(api_key=api_key)
        return genai.GenerativeModel('gemini-2.5-flash')
    except:
        return None

gemini_model = init_gemini()

@st.cache_resource
def load_model():
    try:
        with open('model.pkl', 'rb') as f:
            return pickle.load(f)
    except FileNotFoundError:
        st.warning("⚠️ ML Model not found. Please run `train_model.py` first.")
        # Return a dummy mock if file not found to prevent crash
        class MockModel:
            def predict(self, X): return np.array([15.5] * len(X))
        return MockModel()

ml_model = load_model()

# Session State
if 'user_role' not in st.session_state:
    st.session_state['user_role'] = 'farmer'
if 'user_id' not in st.session_state:
    # unique static UUID for demo purposes to satisfy FK constraints
    st.session_state['user_id'] = 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11' 

# --- 3. HELPER FUNCTIONS ---
def predict_credits(soil, fertilizer, crop):
    # crop_map: Wheat=0, Corn=1, Soy=2
    crop_map = {'Wheat': 0, 'Corn': 1, 'Soy': 2}
    crop_val = crop_map.get(crop, 0)
    
    input_data = pd.DataFrame({
        'soil_quality': [soil],
        'fertilizer_usage': [fertilizer],
        'crop_type': [crop_val]
    })
    
    try:
        prediction = ml_model.predict(input_data)[0]
        return round(max(prediction, 0), 2)
    except Exception as e:
        # st.error(f"Prediction Error: {e}") 
        # Fallback for when model is not perfectly loaded or feature mismatch
        return 0.0

def calculate_sustainability(soil, fertilizer):
    # Simple logic: High soil + Low fertilizer = High Score
    score = (soil * 5) + (300 - fertilizer) * 0.2
    return max(0, min(100, int(score)))

# --- 4. UI PAGES ---

def page_dashboard():
    st.title("One-View Dashboard")
    st.markdown("Welcome back, **Farm Manager**. Here is your real-time sustainability overview.")
    st.markdown("---")
    
    # Initialize Defaults
    metrics = {"credits": 0, "revenue": 0, "area": 0, "pending": 0}
    sust_score = 0
    crop_counts = {'Wheat': 0, 'Corn': 0, 'Soy': 0, 'Other': 0}
    
    if supabase:
        try:
            # 1. Fetch Farms Data
            farms_response = supabase.table("farms").select("*").eq("user_id", st.session_state['user_id']).execute()
            farms = farms_response.data
            
            if farms:
                # Calculate Metrics
                metrics['area'] = len(farms) # Assuming 1 farm = 1 unit area for MVP, or add area column later
                metrics['credits'] = sum(f['potential_credits'] or 0 for f in farms)
                metrics['pending'] = sum(1 for f in farms if not f['is_verified'])
                
                # Avg Sustainability Score
                scores = [f['sustainability_score'] for f in farms if f['sustainability_score'] is not None]
                if scores:
                    sust_score = int(sum(scores) / len(scores))
                
                # Crop Distribution
                for f in farms:
                    ctype = f.get('crop_type', 'Other')
                    if ctype in crop_counts:
                        crop_counts[ctype] += 1
                    else:
                        crop_counts['Other'] += 1

            # 2. Fetch Listings Data (Revenue)
            # Assuming revenue comes from 'sold' listings
            listings_response = supabase.table("listings").select("*").eq("status", "sold").execute()
            sold_listings = listings_response.data
            if sold_listings:
               metrics['revenue'] = sum(l['price_per_ton'] * l['credits_available'] for l in sold_listings)
               
        except Exception as e:
            st.error(f"Real-time Data Sync Error: {e}")
            
    # ROW 1: Gauge + Crop Distribution + Quick Actions
    g_col1, g_col2, g_col3 = st.columns([1, 1, 1])
    
    with g_col1:
        st.markdown("**Sustainability Score**")
        fig_gauge = go.Figure(go.Indicator(
            mode = "gauge+number",
            value = sust_score,
            number = {'font': {'size': 40, 'color': '#0F172A'}},
            gauge = {
                'axis': {'range': [None, 100], 'tickwidth': 1, 'tickcolor': "#E2E8F0"},
                'bar': {'color': "#15803D"},
                'bgcolor': "white",
                'borderwidth': 2,
                'bordercolor': "#E2E8F0",
                'steps': [{'range': [0, 100], 'color': "#F1F5F9"}],
                'threshold': {'line': {'color': "#15803D", 'width': 4}, 'thickness': 0.75, 'value': sust_score}
            }
        ))
        fig_gauge.update_layout(height=250, margin=dict(l=20, r=20, t=20, b=20), paper_bgcolor="rgba(0,0,0,0)", font={'family': "Plus Jakarta Sans"})
        st.plotly_chart(fig_gauge, use_container_width=True)

    with g_col2:
        st.markdown("**Crop Distribution**")
        labels = list(crop_counts.keys())
        values = list(crop_counts.values())
        
        # Handle empty case
        if sum(values) == 0:
            labels = ["No Data"]
            values = [1]
            colors = ['#E2E8F0']
        else:
            colors = ['#15803D', '#166534', '#86EFAC', '#BBF7D0']

        fig_pie = go.Figure(data=[go.Pie(labels=labels, values=values, hole=.6)])
        fig_pie.update_traces(hoverinfo='label+percent', textinfo='value', textfont_size=15,
                              marker=dict(colors=colors, line=dict(color='#FFFFFF', width=2)))
        fig_pie.update_layout(height=250, margin=dict(l=20, r=20, t=20, b=20), showlegend=False, paper_bgcolor="rgba(0,0,0,0)", font={'family': "Plus Jakarta Sans"})
        st.plotly_chart(fig_pie, use_container_width=True)

    with g_col3:
        st.markdown("**Quick Actions**")
        if metrics['pending'] > 0:
            st.info(f"⚠️ **{metrics['pending']} Farms** pending verification.")
        else:
            st.success("✅ All farms verified.")
            
        if st.button("Calculate Potential Credits", key="dash_calc_btn_new", use_container_width=True):
            st.session_state['show_calc_modal'] = True
        st.markdown(" ")
        st.button("📄 Generate Report", key="rep_btn", use_container_width=True)
        st.button("📥 Export Data", key="export_btn", use_container_width=True)

    # ROW 2: Revenue Trend
    st.markdown("### Financial Overview")
    
    # Mock Monthly Data
    months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul']
    revenue_data = [12000, 15000, 14000, 18000, 22000, 25000, 18750]
    credits_data = [1000, 1100, 1050, 1300, 1450, 1600, 1250]

    fig_trend = go.Figure()
    fig_trend.add_trace(go.Scatter(x=months, y=revenue_data, mode='lines+markers', name='Revenue ($)', line=dict(color='#15803D', width=3)))
    fig_trend.add_trace(go.Scatter(x=months, y=credits_data, mode='lines', name='Credits (t)', line=dict(color='#64748B', width=2, dash='dot'), yaxis='y2'))

    fig_trend.update_layout(
        height=350,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={'family': "Plus Jakarta Sans"},
        xaxis=dict(showgrid=False),
        yaxis=dict(title="Revenue ($)", showgrid=True, gridcolor='#E2E8F0'),
        yaxis2=dict(title="Credits (t)", overlaying='y', side='right', showgrid=False),
        hovermode="x unified",
        margin=dict(l=0, r=0, t=20, b=0),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    st.plotly_chart(fig_trend, use_container_width=True)
    
    # ROW 3: Recent Activity
    st.markdown("### Recent Activity")
    activity_data = [
        {"Date": "2024-06-15", "Event": "Carbon Credits Sold", "Details": "500t @ $15/t", "Status": "Completed"},
        {"Date": "2024-06-12", "Event": "Farm Audit", "Details": "Green Valley Farm", "Status": "Pending"},
        {"Date": "2024-06-10", "Event": "New Farm Registered", "Details": "River Side Sector B", "Status": "Success"},
    ]
    st.dataframe(pd.DataFrame(activity_data), use_container_width=True, hide_index=True)

    if st.session_state.get('show_calc_modal'):
        with st.expander("🧮 Credit Calculator", expanded=True):
            mc1, mc2 = st.columns(2)
            m_soil = mc1.slider("Soil Quality", 1, 10, 7)
            m_crop = mc2.selectbox("Crop Type", ["Wheat", "Corn", "Soy"])
            m_fert = st.number_input("Fertilizer (kg)", 50, 300, 150)
            
            est = predict_credits(m_soil, m_fert, m_crop)
            st.success(f"Est. Credits: **{est} tCO₂e**")
            if st.button("Close Calculator"):
                st.session_state['show_calc_modal'] = False


def page_my_farms():
    st.title("🚜 My Farms Management")
    
    # 1. Add Farm Form
    with st.expander("➕ Register New Farm", expanded=False):
        with st.form("add_farm"):
            st.subheader("Farm Details")
            c1, c2 = st.columns(2)
            name = c1.text_input("Farm Name", placeholder="e.g. Green Valley Sector A")
            loc_coords = c2.text_input("Coordinates (Lat, Lon)", placeholder="e.g. 40.7128, -74.0060")
            
            c3, c4, c5 = st.columns(3)
            soil = c3.slider("Soil Quality (1-10)", 1, 10, 5, help="1=Poor, 10=Excellent")
            crop = c4.selectbox("Crop Type", ["Wheat", "Corn", "Soy", "Rice", "Other"])
            fert = c5.number_input("Fertilizer Usage (kg)", 0, 5000, 100)
            
            uploaded_file = st.file_uploader("Upload Land Documents (PDF/Img)")
            
            submitted = st.form_submit_button("🌱 Register Farm", type="primary")
            
            if submitted:
                if not name:
                    st.error("Please provide a farm name.")
                else:
                    # 1. Predict & Calculate
                    credits = predict_credits(soil, fert, crop)
                    score = calculate_sustainability(soil, fert)
                    
                    # 2. Save to DB
                    farm_data = {
                        "name": name,
                        "soil_type": str(soil),
                        "crop_type": crop,
                        "fertilizer_usage": fert,
                        "sustainability_score": score,
                        "potential_credits": float(credits),
                        "user_id": st.session_state['user_id']
                        # location_lat/lon parsing skipped for MVP stability, can add later
                    }
                    
                    if supabase:
                        try:
                            supabase.table("farms").insert(farm_data).execute()
                            st.success(f"Farm '{name}' registered successfully! Est. Credits: {credits} tCO₂e")
                            time.sleep(1) # wait for propagation
                            st.rerun()
                        except Exception as e:
                            st.error(f"Database Error: {e}")
                    else:
                        st.error("Database connection failed.")

    # 2. List Farms
    st.markdown("### Your Registered Farms")
    if supabase:
        try:
            response = supabase.table("farms").select("*").eq("user_id", st.session_state['user_id']).order('created_at', desc=True).execute()
            farms = response.data
            
            if farms:
                # Create a clean display DF
                df_farms = pd.DataFrame(farms)
                # Select specific columns for display
                display_cols = ['name', 'crop_type', 'soil_type', 'potential_credits', 'sustainability_score', 'is_verified', 'created_at']
                
                # Check if columns exist (safety check)
                existing_cols = [c for c in display_cols if c in df_farms.columns]
                
                st.dataframe(
                    df_farms[existing_cols], 
                    column_config={
                        "created_at": st.column_config.DatetimeColumn("Registered On", format="D MMM YYYY"),
                        "potential_credits": st.column_config.NumberColumn("Credits (t)", format="%.2f"),
                        "sustainability_score": st.column_config.ProgressColumn("Sustainability", min_value=0, max_value=100, format="%d"),
                        "is_verified": st.column_config.CheckboxColumn("Verified"),
                    },
                    use_container_width=True,
                    hide_index=True
                )
            else:
                st.info("No farms registered yet. Add your first farm above!")
        except Exception as e:
            st.error(f"Failed to fetch farms: {e}")


def page_marketplace():
    st.title("🛒 Carbon Marketplace")
    
    tab1, tab2 = st.tabs(["Buy Credits", "List My Credits"])
    
    # --- TAB 1: BUY CREDITS ---
    with tab1:
        st.subheader("Available Listings")
        if supabase:
            try:
                # Fetch only active listings
                response = supabase.table("listings").select("*, farms(name, crop_type, is_verified)").eq("status", "active").execute()
                listings = response.data
                
                if listings:
                    cols = st.columns(3)
                    for idx, item in enumerate(listings):
                        with cols[idx % 3]:
                            farm_name = item['farms']['name'] if item.get('farms') else "Unknown Farm"
                            is_verified = item['farms']['is_verified'] if item.get('farms') else False
                            badge_html = "<span class='badge'>Verified</span>" if is_verified else "<span class='badge' style='background:#F1F5F9; color:#64748B;'>Pending</span>"
                            
                            st.markdown(f"""
                            <div class="market-card">
                                <div class="market-header">
                                    <div>
                                        <div style="font-weight: 600; font-size: 1rem; margin-bottom: 0.25rem;">{farm_name}</div>
                                        <div style="font-size: 0.75rem; color: #64748B;">Seller ID: {item['farm_id'][:8]}...</div>
                                    </div>
                                    {badge_html}
                                </div>
                                
                                <div style="margin-top: auto; margin-bottom: 1.5rem;">
                                    <div style="display: flex; justify-content: space-between; margin-bottom: 0.5rem; align-items: baseline;">
                                        <span style="color: #64748B; font-size: 0.875rem;">Volume</span>
                                        <span class="price-tag" style="font-weight: 600; color: #0F172A;">{item['credits_available']} t</span>
                                    </div>
                                    <div style="display: flex; justify-content: space-between; align-items: baseline;">
                                        <span style="color: #64748B; font-size: 0.875rem;">Price</span>
                                        <span class="price-tag" style="font-weight: 600; color: #0F172A; font-size: 1.125rem;">${item['price_per_ton']}</span>
                                    </div>
                                </div>
                            </div>
                            """, unsafe_allow_html=True)
                            
                            # Buy Action
                            if st.button("Buy Now", key=f"buy_{item['id']}", use_container_width=True):
                                # Update status to sold
                                supabase.table("listings").update({"status": "sold"}).eq("id", item['id']).execute()
                                st.success("🎉 Purchase Successful!")
                                time.sleep(1)
                                st.rerun()
                else:
                    st.info("No active listings available at the moment.")
            except Exception as e:
                st.error(f"Marketplace Error: {e}")
                
    # --- TAB 2: SELL CREDITS ---
    with tab2:
        st.subheader("List Your Credits")
        
        # Fetch user's farms to populate dropdown
        my_farms = []
        if supabase:
            try:
                f_res = supabase.table("farms").select("id, name, potential_credits").eq("user_id", st.session_state['user_id']).execute()
                my_farms = f_res.data
            except:
                pass
        
        if not my_farms:
            st.warning("You need to register a farm first before listing credits.")
        else:
            with st.form("sell_form"):
                # Create options dict
                farm_opts = {f['name']: f for f in my_farms}
                selected_name = st.selectbox("Select Farm", list(farm_opts.keys()))
                selected_farm = farm_opts[selected_name]
                
                max_creds = float(selected_farm['potential_credits'])
                
                st.caption(f"Available Potential Credits: {max_creds} t")
                
                amount = st.number_input("Amount to Sell (t)", 1.0, max_creds, min(100.0, max_creds))
                price = st.number_input("Price per Ton ($)", 5.0, 100.0, 15.0)
                
                if st.form_submit_button("🚀 List on Market"):
                    listing_data = {
                        "farm_id": selected_farm['id'],
                        "credits_available": amount,
                        "price_per_ton": price,
                        "status": "active"
                    }
                    try:
                        supabase.table("listings").insert(listing_data).execute()
                        st.success(f"Listed {amount} credits @ ${price}/ton")
                        time.sleep(1)
                        st.rerun()
                    except Exception as e:
                        st.error(f"Listing Failed: {e}")

def page_ai_advisor():
    st.title("🤖 AI Farm Advisor")
    
    st.markdown("Ask Gemini how to improve your sustainability score and revenue.")
    
    col1, col2 = st.columns([1, 2])
    with col1:
        st.subheader("Farm Profile")
        f_soil = st.slider("Current Soil Quality", 1, 10, 6)
        f_fert = st.slider("Fertilizer Usage", 50, 300, 200)
        f_crop = st.selectbox("Current Crop", ["Wheat", "Corn", "Soy"])
        
    with col2:
        st.subheader("Gemini Recommendations")
        if st.button("✨ Analyze My Farm"):
            if gemini_model:
                prompt = f"""
                Act as an expert agronomist. Analyze a farm with:
                - Soil Quality: {f_soil}/10
                - Fertilizer Usage: {f_fert} kg
                - Crop: {f_crop}
                
                Suggest 3 specific actionable steps to increase Carbon Credits and Sustainability Score.
                Keep it concise and bulleted.
                """
                
                with st.spinner("Analyzing farm data..."):
                    try:
                        response = gemini_model.generate_content(prompt)
                        st.markdown(response.text)
                    except Exception as e:
                        st.warning(f"⚠️ AI API Error (Quota/Network). Showing simulation data instead.\n\n*Error details: {e}*")
                        st.markdown("""
                        **🌱 Simulated Advice:**
                        *   **Optimize Nitrogen Application:** Your fertilizer usage (200kg) is high. Switching to split-application of nitrogen can reduce emissions by 15% and save costs.
                        *   **Introduce Cover Crops:** Planting legume cover crops (like clover) in the off-season will naturally fix nitrogen and improve your soil quality (currently 6/10).
                        *   **Implement No-Till Farming:** Reducing soil disturbance captures more carbon. For Wheat/Corn, this could generate an additional **$12/hectare** in carbon credits.
                        """)

# --- 5. MAIN NAVIGATION ---
pages = {
    "Dashboard": page_dashboard,
    "My Farms": page_my_farms,
    "Marketplace": page_marketplace,
    "AI Advisor": page_ai_advisor
}

with st.sidebar:
    st.markdown("### Navigation")
    selection = st.radio(
        "Go to", 
        list(pages.keys()), 
        label_visibility="collapsed"
    )
    
    st.markdown("---")
    st.markdown("### User Profile")
    st.markdown("""
        <div style="display: flex; align-items: center; gap: 10px; padding: 10px; background: #F8FAFC; border-radius: 8px; border: 1px solid #E2E8F0;">
            <div style="width: 40px; height: 40px; background: #15803D; border-radius: 50%; display: flex; align-items: center; justify-content: center; color: white; font-weight: bold;">FM</div>
            <div>
                <div style="font-weight: 600; font-size: 0.9rem;">Farm Manager</div>
                <div style="font-size: 0.75rem; color: #64748B;">Standard Plan</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

# Render selected page
pages[selection]()
