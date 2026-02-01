import streamlit as st
import pandas as pd
import numpy as np
import os
import sys
from datetime import datetime, timedelta
import PyPDF2
import re
import pickle
import tensorflow as tf
from io import BytesIO
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import warnings
warnings.filterwarnings('ignore')

# Page configuration
st.set_page_config(
    page_title="Health Risk Prediction Bot",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        color: #2E86AB;
        text-align: center;
        margin-bottom: 2rem;
        font-weight: bold;
    }
    .sub-header {
        font-size: 1.8rem;
        color: #A23B72;
        margin-top: 1.5rem;
        margin-bottom: 1rem;
        font-weight: 600;
    }
    .card {
        background-color: #f8f9fa;
        border-radius: 10px;
        padding: 20px;
        margin: 10px 0;
        border-left: 5px solid #2E86AB;
    }
    .risk-high {
        color: #e74c3c;
        font-weight: bold;
    }
    .risk-medium {
        color: #f39c12;
        font-weight: bold;
    }
    .risk-low {
        color: #27ae60;
        font-weight: bold;
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border-radius: 10px;
        padding: 15px;
        margin: 10px 0;
    }
    .feature-card {
        background: white;
        border-radius: 10px;
        padding: 20px;
        margin: 10px 0;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        border: 1px solid #e0e0e0;
    }
    .stButton>button {
        width: 100%;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        padding: 12px 24px;
        border-radius: 8px;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)

# Session state initialization
if 'user_data' not in st.session_state:
    st.session_state.user_data = {
        'name': '',
        'age': '',
        'gender': '',
        'medical_data': None,
        'nutrition_data': None
    }
if 'current_page' not in st.session_state:
    st.session_state.current_page = 'home'

# Path configurations
BASE_DIR = r"S:\btp"
NUTRITION_DB_FILE = os.path.join(BASE_DIR, "ALL ITEMS", "cleaned_merged_unique_output.xlsx")
MODEL_FILE = os.path.join(BASE_DIR, "disease_model_tf.keras")
SCALER_FILE = os.path.join(BASE_DIR, "scaler.pkl")

# Create a temporary directory for user uploads
TEMP_DIR = os.path.join(BASE_DIR, "temp_uploads")
os.makedirs(TEMP_DIR, exist_ok=True)

# Helper functions
def parse_meal_details(meal_text):
    """Parse meal details into food items and quantities"""
    if not meal_text or meal_text.lower() in ["skipped", "na", ""]:
        return []
    
    meal_text = meal_text.replace("'", "").replace(",", " ").strip()
    while "  " in meal_text:
        meal_text = meal_text.replace("  ", " ")
    
    parts = meal_text.split()
    parsed = []
    i = 0
    
    while i < len(parts):
        if (i + 3 < len(parts) and 
            parts[i].replace(".", "").isdigit() and 
            parts[i + 1] == "gm" and 
            parts[i + 2] == "of"):
            
            try:
                quantity = float(parts[i]) / 100
                food_item = "100 gm of " + parts[i + 3]
                parsed.append((quantity, food_item))
                i += 4
            except:
                i += 1
        else:
            i += 1
    
    return parsed

def calculate_nutrition_totals(parsed_meals):
    """Calculate total nutrition from meal list"""
    try:
        nutrition_db = pd.read_excel(NUTRITION_DB_FILE)
    except:
        st.error("Nutrition database not found!")
        return {}
    
    totals = {
        "Carbohydrate": 0.0, "Fiber": 0.0, "Sugar": 0.0, 
        "Fat": 0.0, "Saturated Fat": 0.0, "Polyunsaturated Fat": 0.0,
        "Monounsaturated Fat": 0.0, "Trans Fat": 0.0, "Cholesterol": 0.0,
        "Sodium": 0.0, "Potassium": 0.0, "Vitamin A": 0.0,
        "Calcium": 0.0, "Iron": 0.0
    }
    
    for quantity, food_item in parsed_meals:
        lookup_key = " ".join(food_item.lower().split())
        nutrition_db["Food Item Clean"] = nutrition_db["Food Item"].str.lower().str.strip()
        db_row = nutrition_db[nutrition_db["Food Item Clean"] == lookup_key]
        
        if not db_row.empty:
            for nutrient in totals.keys():
                try:
                    nutrient_value = float(db_row[nutrient].iloc[0])
                    totals[nutrient] += nutrient_value * quantity
                except:
                    continue
    
    return totals

def extract_medical_report(file):
    """Extract medical data from PDF report"""
    medical_data = {}
    
    try:
        pdf_reader = PyPDF2.PdfReader(file)
        text = ""
        for page in pdf_reader.pages:
            text += page.extract_text() + "\n"
        
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        
        # Health-related keywords
        health_keywords = [
            "creatinine", "gfr", "urea", "uric acid", "ast", "alt", "ggtp", 
            "bilirubin", "protein", "albumin", "hdl", "ldl", "vldl", "non-hdl",
            "cholesterol", "triglycerides", "sodium", "potassium", "calcium",
            "glucose", "hemoglobin", "tsh", "vitamin", "iron"
        ]
        
        value_pattern = r"(\d+\.?\d*)"
        
        for i, line in enumerate(lines):
            line_lower = line.lower()
            
            # Skip metadata
            if any(kw in line_lower for kw in ["name", "lab no", "ref by", "collected", "reported", "page"]):
                continue
            
            # Check for health parameters
            for keyword in health_keywords:
                if keyword in line_lower:
                    # Look for numbers in the line
                    value_match = re.search(value_pattern, line)
                    if value_match:
                        value = float(value_match.group(1))
                        
                        # Standardize key names
                        if "creatinine" in keyword:
                            key = "creatinine"
                        elif "gfr" in keyword:
                            key = "gfr_estimated"
                        elif "urea" in keyword and "nitrogen" not in keyword:
                            key = "urea"
                        elif "uric" in keyword:
                            key = "uric_acid"
                        elif "ast" in keyword or "sgot" in keyword:
                            key = "ast"
                        elif "alt" in keyword or "sgpt" in keyword:
                            key = "alt"
                        elif "ggtp" in keyword or "gamm" in keyword:
                            key = "ggtp"
                        elif "total cholesterol" in keyword:
                            key = "cholesterol_total"
                        elif "hdl" in keyword:
                            key = "hdl_cholesterol"
                        elif "ldl" in keyword:
                            key = "ldl_cholesterol"
                        elif "triglycerides" in keyword:
                            key = "triglycerides"
                        elif "glucose" in keyword:
                            key = "glucose"
                        elif "bilirubin" in keyword and "total" in keyword:
                            key = "bilirubin_total"
                        elif "bilirubin" in keyword and "direct" in keyword:
                            key = "bilirubin_direct"
                        elif "total protein" in keyword:
                            key = "total_protein"
                        elif "albumin" in keyword:
                            key = "albumin"
                        elif "sodium" in keyword:
                            key = "sodium"
                        elif "potassium" in keyword:
                            key = "potassium"
                        elif "calcium" in keyword:
                            key = "calcium"
                        else:
                            key = keyword.replace(" ", "_").lower()
                        
                        medical_data[key] = value
                        break
    
    except Exception as e:
        st.error(f"Error reading PDF: {e}")
    
    return medical_data if medical_data else None

def predict_diseases(blood_data, nutrient_data):
    """Predict diseases using trained model"""
    try:
        if not os.path.exists(MODEL_FILE):
            st.error("Disease prediction model not found. Using fallback risk assessment.")
            return fallback_risk_assessment(blood_data, nutrient_data)
        
        model = tf.keras.models.load_model(MODEL_FILE)
        with open(SCALER_FILE, 'rb') as f:
            scaler = pickle.load(f)
    except Exception as e:
        st.warning(f"Could not load model: {e}")
        return fallback_risk_assessment(blood_data, nutrient_data)
    
    # Define expected features
    feature_names = [
        'creatinine', 'gfr_estimated', 'urea', 'urea_nitrogen_blood', 'bun_creatinine_ratio',
        'uric_acid', 'ast', 'alt', 'ggtp', 'alkaline_phosphatase', 'bilirubin_total',
        'bilirubin_direct', 'bilirubin_indirect', 'total_protein', 'albumin', 'a_g_ratio',
        'globulin', 'cholesterol_total', 'triglycerides', 'hdl_cholesterol', 'ldl_cholesterol',
        'vldl_cholesterol', 'non_hdl_cholesterol', 'Carbohydrate', 'Fiber', 'Sugar', 'Fat',
        'Saturated Fat', 'Polyunsaturated Fat', 'Monounsaturated Fat', 'Trans Fat',
        'Cholesterol', 'Sodium', 'Potassium', 'Vitamin A', 'Calcium', 'Iron'
    ]
    
    # Combine data
    combined_data = {**blood_data, **nutrient_data}
    
    # Create DataFrame with expected features
    df = pd.DataFrame([combined_data])
    
    # Fill missing values with reasonable defaults
    defaults = {
        'creatinine': 1.0, 'gfr_estimated': 90, 'urea': 30, 'urea_nitrogen_blood': 15,
        'bun_creatinine_ratio': 15, 'uric_acid': 5.0, 'ast': 25, 'alt': 25,
        'ggtp': 30, 'alkaline_phosphatase': 80, 'bilirubin_total': 0.8,
        'bilirubin_direct': 0.2, 'bilirubin_indirect': 0.6, 'total_protein': 7.0,
        'albumin': 4.0, 'a_g_ratio': 1.5, 'globulin': 2.5, 'cholesterol_total': 180,
        'triglycerides': 120, 'hdl_cholesterol': 50, 'ldl_cholesterol': 100,
        'vldl_cholesterol': 25, 'non_hdl_cholesterol': 130
    }
    
    for feat in feature_names:
        if feat not in df.columns:
            df[feat] = defaults.get(feat, 0)
    
    try:
        # Scale and predict
        X_scaled = scaler.transform(df.values)
        predictions = model.predict(X_scaled)
        
        diseases = ['Diabetes', 'Hypertension', 'CKD', 'Liver Cirrhosis', 'Hyperlipidemia',
                    'CAD', 'Gout', 'NAFLD', 'Osteoporosis', 'Metabolic Syndrome']
        
        results = {}
        for i, disease in enumerate(diseases):
            prob = predictions[0][i]
            if prob > 0.7:
                risk_level = 'high'
            elif prob > 0.4:
                risk_level = 'medium'
            else:
                risk_level = 'low'
            
            results[disease] = {
                'probability': float(prob),
                'prediction': 'High Risk' if prob > 0.5 else 'Low Risk',
                'risk_level': risk_level
            }
        
        return results
    except Exception as e:
        st.warning(f"Prediction error: {e}")
        return fallback_risk_assessment(blood_data, nutrient_data)

def fallback_risk_assessment(blood_data, nutrient_data):
    """Fallback risk assessment when model is not available"""
    diseases = ['Diabetes', 'Hypertension', 'CKD', 'Liver Cirrhosis', 'Hyperlipidemia',
                'CAD', 'Gout', 'NAFLD', 'Osteoporosis', 'Metabolic Syndrome']
    
    results = {}
    
    # Simple rule-based assessment
    for disease in diseases:
        if disease == 'Diabetes':
            glucose = blood_data.get('glucose', 100)
            sugar_intake = nutrient_data.get('Sugar', 50)
            risk_score = min((glucose - 100) / 50 + (sugar_intake - 50) / 100, 1)
        
        elif disease == 'Hypertension':
            sodium = nutrient_data.get('Sodium', 2000)
            risk_score = min((sodium - 2000) / 1000, 1)
        
        elif disease == 'Hyperlipidemia':
            cholesterol = blood_data.get('cholesterol_total', 180)
            risk_score = min((cholesterol - 180) / 100, 1)
        
        else:
            risk_score = np.random.uniform(0.1, 0.5)
        
        if risk_score > 0.7:
            risk_level = 'high'
        elif risk_score > 0.4:
            risk_level = 'medium'
        else:
            risk_level = 'low'
        
        results[disease] = {
            'probability': risk_score,
            'prediction': 'High Risk' if risk_score > 0.5 else 'Low Risk',
            'risk_level': risk_level
        }
    
    return results

def generate_advice(disease_results, blood_data, nutrient_data, user_info):
    """Generate personalized advice based on predictions"""
    advice = []
    
    # General health tips
    general_advice = [
        "Drink at least 8 glasses of water daily",
        "Aim for 7-8 hours of quality sleep each night",
        "Manage stress through meditation or yoga",
        "Avoid smoking and limit alcohol consumption",
        "Maintain a healthy weight through balanced diet and exercise"
    ]
    
    # Disease-specific advice
    disease_rules = {
        'Diabetes': {
            'features': ['glucose', 'Sugar'],
            'thresholds': [100, 50],
            'advice': [
                "Monitor blood sugar levels regularly",
                "Reduce sugar and refined carbohydrate intake",
                "Include fiber-rich foods like oats and legumes",
                "Exercise for 30 minutes daily",
                "Maintain healthy body weight"
            ]
        },
        'Hypertension': {
            'features': ['Sodium', 'Potassium'],
            'thresholds': [2300, 3500],
            'advice': [
                "Limit sodium intake to less than 2300 mg/day",
                "Increase potassium-rich foods (bananas, spinach, sweet potatoes)",
                "Reduce processed and packaged foods",
                "Practice stress management techniques",
                "Limit caffeine intake"
            ]
        },
        'Hyperlipidemia': {
            'features': ['cholesterol_total', 'Saturated Fat'],
            'thresholds': [200, 20],
            'advice': [
                "Choose lean protein sources",
                "Increase omega-3 fatty acids (fish, walnuts, flaxseeds)",
                "Limit saturated and trans fats",
                "Include soluble fiber (oats, barley, beans)",
                "Exercise regularly to improve cholesterol profile"
            ]
        },
        'CKD': {
            'features': ['creatinine', 'gfr_estimated'],
            'thresholds': [1.2, 60],
            'advice': [
                "Monitor kidney function regularly",
                "Control blood pressure and blood sugar",
                "Limit protein intake if advised by doctor",
                "Stay hydrated but avoid excessive fluid",
                "Avoid NSAIDs unless prescribed"
            ]
        }
    }
    
    # Add personalized introduction
    if user_info.get('name'):
        advice.append(f"## 👤 Personalized Health Plan for {user_info['name']}")
    else:
        advice.append("## 👤 Your Personalized Health Plan")
    
    # Add general advice
    advice.append("### 🌟 General Health Recommendations")
    for tip in general_advice:
        advice.append(f"- ✅ {tip}")
    
    # Add disease-specific advice
    high_risk_diseases = [d for d, r in disease_results.items() if r['probability'] > 0.4]
    
    if high_risk_diseases:
        advice.append("\n### 🚨 Focus Areas for Improvement")
        for disease in high_risk_diseases:
            if disease in disease_rules:
                advice.append(f"\n#### **{disease}** (Risk: {disease_results[disease]['risk_level'].upper()})")
                for rec in disease_rules[disease]['advice']:
                    advice.append(f"- 📝 {rec}")
    
    # Add nutritional advice based on intake
    advice.append("\n### 🥗 Nutritional Guidance")
    
    if nutrient_data.get('Sugar', 0) > 50:
        advice.append("- ⚠️ Reduce sugar intake to below 50g per day")
    
    if nutrient_data.get('Sodium', 0) > 2300:
        advice.append("- ⚠️ Limit sodium intake to below 2300mg per day")
    
    if nutrient_data.get('Fiber', 0) < 25:
        advice.append("- 🌿 Increase fiber intake to 25-30g per day")
    
    if nutrient_data.get('Saturated Fat', 0) > 20:
        advice.append("- 🥑 Replace saturated fats with unsaturated fats")
    
    return "\n".join(advice)

# Streamlit App Layout
def main():
    st.markdown("<h1 class='main-header'>🏥 Health Risk Prediction Bot</h1>", unsafe_allow_html=True)
    
    # Sidebar navigation
    with st.sidebar:
        st.image("https://cdn-icons-png.flaticon.com/512/2917/2917995.png", width=100)
        st.title("Navigation")
        
        pages = {
            "🏠 Home": "home",
            "📤 Upload Medical Report": "medical_report",
            "🍽️ Analyze Diet": "diet_analysis",
            "📊 Health Analysis": "health_analysis",
            "📋 Generate Report": "generate_report"
        }
        
        selected = st.radio("Go to:", list(pages.keys()))
        st.session_state.current_page = pages[selected]
        
        st.divider()
        
        # User info input (optional)
        st.markdown("### 👤 Your Information (Optional)")
        name = st.text_input("Your Name", value=st.session_state.user_data['name'])
        age = st.number_input("Age", min_value=1, max_value=120, value=st.session_state.user_data['age'] or 30)
        gender = st.selectbox("Gender", ["", "Male", "Female", "Other"], index=0)
        
        if name:
            st.session_state.user_data['name'] = name
        if age:
            st.session_state.user_data['age'] = age
        if gender:
            st.session_state.user_data['gender'] = gender
        
        st.divider()
        st.info("💡 **Tip:** Start by uploading your medical report for the most accurate analysis.")
    
    # Page routing
    if st.session_state.current_page == 'home':
        render_home_page()
    elif st.session_state.current_page == 'medical_report':
        render_medical_report()
    elif st.session_state.current_page == 'diet_analysis':
        render_diet_analysis()
    elif st.session_state.current_page == 'health_analysis':
        render_health_analysis()
    elif st.session_state.current_page == 'generate_report':
        render_generate_report()

def render_home_page():
    st.markdown("<h2 class='sub-header'>Welcome to Your Personal Health Assistant</h2>", unsafe_allow_html=True)
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("""
        <div class="feature-card">
        <h3>🤖 What This Bot Can Do</h3>
        <p>Upload your medical reports and dietary information to get personalized health insights and risk assessments.</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
        <div class="feature-card">
        <h3>🩺 Key Features</h3>
        <ul>
        <li><strong>Medical Report Analysis:</strong> Extract and analyze lab results from PDF reports</li>
        <li><strong>Diet Analysis:</strong> Calculate nutritional values from your meals</li>
        <li><strong>Disease Risk Prediction:</strong> Assess risk for 10 common diseases</li>
        <li><strong>Personalized Recommendations:</strong> Get actionable health advice</li>
        <li><strong>Comprehensive Reports:</strong> Generate detailed health reports</li>
        </ul>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="metric-card">
        <h3>🚀 Quick Start</h3>
        <ol>
        <li>Upload your medical report</li>
        <li>Enter your dietary information</li>
        <li>Get instant analysis</li>
        <li>View recommendations</li>
        </ol>
        </div>
        """, unsafe_allow_html=True)
        
        if st.button("📤 Start with Medical Report", use_container_width=True):
            st.session_state.current_page = 'medical_report'
            st.rerun()
        
        if st.button("🍽️ Start with Diet Analysis", use_container_width=True):
            st.session_state.current_page = 'diet_analysis'
            st.rerun()
    
    # Show demo data
    st.markdown("### 📋 Sample Health Parameters We Analyze")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        **Blood Tests:**
        - Creatinine
        - Cholesterol
        - Triglycerides
        - Blood Sugar
        - Liver Enzymes
        """)
    
    with col2:
        st.markdown("""
        **Nutrition:**
        - Carbohydrates
        - Proteins
        - Fats
        - Vitamins
        - Minerals
        """)
    
    with col3:
        st.markdown("""
        **Disease Risk:**
        - Diabetes
        - Hypertension
        - Heart Disease
        - Kidney Disease
        - Liver Conditions
        """)
    
    # Quick stats
    st.markdown("---")
    st.markdown("### 📊 Why Use This Tool?")
    
    stats = st.columns(4)
    with stats[0]:
        st.metric("Diseases Analyzed", "10+")
    with stats[1]:
        st.metric("Nutrition Parameters", "15+")
    with stats[2]:
        st.metric("Medical Parameters", "25+")
    with stats[3]:
        st.metric("Response Time", "< 1 min")

def render_medical_report():
    st.markdown("<h2 class='sub-header'>🩺 Upload Medical Report</h2>", unsafe_allow_html=True)
    
    st.info("""
    **Supported Reports:**
    - Dr. Lal Path Labs PDF reports
    - Any lab report with blood parameters in PDF format
    - We'll extract key health parameters automatically
    """)
    
    uploaded_file = st.file_uploader("Choose a PDF file", type="pdf")
    
    if uploaded_file is not None:
        with st.spinner("🔍 Processing medical report..."):
            medical_data = extract_medical_report(BytesIO(uploaded_file.getvalue()))
            
            if medical_data:
                st.success(f"✅ Successfully extracted {len(medical_data)} health parameters!")
                
                # Display extracted data
                st.markdown("### 📋 Extracted Health Parameters")
                
                # Convert to DataFrame for better display
                df_display = pd.DataFrame({
                    'Parameter': list(medical_data.keys()),
                    'Value': list(medical_data.values()),
                    'Unit': ['mg/dL' if 'cholesterol' in k or 'glucose' in k or 'creatinine' in k else 
                             'U/L' if 'ast' in k or 'alt' in k or 'ggtp' in k else 
                             'g/dL' if 'protein' in k or 'albumin' in k else
                             'mg' if 'Sodium' in k or 'Potassium' in k else
                             'g' if 'Carbohydrate' in k or 'Fat' in k else
                             'IU' for k in medical_data.keys()]
                })
                
                st.dataframe(df_display, use_container_width=True)
                
                # Store in session state
                st.session_state.user_data['medical_data'] = medical_data
                
                # Show quick insights
                st.markdown("### 💡 Quick Insights")
                
                insights = []
                if 'glucose' in medical_data:
                    glucose = medical_data['glucose']
                    if glucose > 126:
                        insights.append(f"⚠️ **High Blood Sugar:** {glucose} mg/dL (Normal: 70-110 mg/dL)")
                    elif glucose < 70:
                        insights.append(f"⚠️ **Low Blood Sugar:** {glucose} mg/dL")
                
                if 'cholesterol_total' in medical_data:
                    chol = medical_data['cholesterol_total']
                    if chol > 200:
                        insights.append(f"⚠️ **High Cholesterol:** {chol} mg/dL (Normal: <200 mg/dL)")
                
                if 'creatinine' in medical_data:
                    creat = medical_data['creatinine']
                    if creat > 1.2:
                        insights.append(f"⚠️ **Elevated Creatinine:** {creat} mg/dL (Normal: 0.6-1.2 mg/dL)")
                
                if insights:
                    for insight in insights:
                        st.warning(insight)
                else:
                    st.success("All extracted parameters appear to be within normal ranges.")
                
                # Next step button
                if st.button("➡️ Proceed to Diet Analysis", use_container_width=True):
                    st.session_state.current_page = 'diet_analysis'
                    st.rerun()
                
            else:
                st.error("❌ Could not extract medical data from the PDF.")
                st.info("Try uploading a different report or manually enter your health parameters below.")
                
                # Manual input option
                with st.expander("📝 Enter Health Parameters Manually"):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        glucose = st.number_input("Blood Glucose (mg/dL)", value=100)
                        cholesterol = st.number_input("Total Cholesterol (mg/dL)", value=180)
                        triglycerides = st.number_input("Triglycerides (mg/dL)", value=120)
                        hdl = st.number_input("HDL Cholesterol (mg/dL)", value=50)
                    
                    with col2:
                        creatinine = st.number_input("Creatinine (mg/dL)", value=1.0)
                        ast = st.number_input("AST/SGOT (U/L)", value=25)
                        alt = st.number_input("ALT/SGPT (U/L)", value=25)
                        blood_pressure = st.text_input("Blood Pressure (mmHg)", "120/80")
                    
                    if st.button("Save Manual Entries"):
                        manual_data = {
                            'glucose': glucose,
                            'cholesterol_total': cholesterol,
                            'triglycerides': triglycerides,
                            'hdl_cholesterol': hdl,
                            'creatinine': creatinine,
                            'ast': ast,
                            'alt': alt,
                            'blood_pressure': blood_pressure
                        }
                        st.session_state.user_data['medical_data'] = manual_data
                        st.success("Manual entries saved!")
                        st.rerun()

def render_diet_analysis():
    st.markdown("<h2 class='sub-header'>🍽️ Diet Analysis</h2>", unsafe_allow_html=True)
    
    st.info("""
    **How it works:**
    1. Enter what you ate for each meal
    2. Use format: "100 gm of rice, 50 gm of dal"
    3. We'll calculate nutritional values automatically
    """)
    
    # Date selection
    selected_date = st.date_input("Select Date", value=datetime.now())
    
    # Meal sections
    sections = [
        ("🌅 Breakfast", "What did you have for breakfast?"),
        ("☀️ Lunch", "What did you have for lunch?"),
        ("🌙 Dinner", "What did you have for dinner?"),
        ("🍎 Snacks", "Any snacks between meals?"),
        ("🥤 Beverages", "Drinks, tea, coffee, etc.")
    ]
    
    meal_details = {}
    
    for icon, section in sections:
        st.subheader(f"{icon} {section}")
        meal_details[section] = st.text_area(
            "",
            placeholder="Example: 100 gm of rice, 50 gm of dal, 1 piece of chapati\nType 'skipped' if you didn't eat this meal",
            height=80,
            key=f"meal_{section}"
        )
    
    if st.button("🔬 Analyze Nutrition", use_container_width=True):
        if not any(meal_details.values()):
            st.warning("Please enter at least one meal to analyze.")
        else:
            with st.spinner("Calculating nutritional values..."):
                # Process all meals
                total_nutrition = {
                    "Carbohydrate": 0.0, "Fiber": 0.0, "Sugar": 0.0, 
                    "Fat": 0.0, "Saturated Fat": 0.0, "Polyunsaturated Fat": 0.0,
                    "Monounsaturated Fat": 0.0, "Trans Fat": 0.0, "Cholesterol": 0.0,
                    "Sodium": 0.0, "Potassium": 0.0, "Vitamin A": 0.0,
                    "Calcium": 0.0, "Iron": 0.0
                }
                
                meal_breakdown = []
                
                for section, meal_text in meal_details.items():
                    if meal_text and meal_text.lower() != "skipped":
                        parsed = parse_meal_details(meal_text)
                        nutrition = calculate_nutrition_totals(parsed)
                        
                        # Add to totals
                        for nutrient in total_nutrition:
                            total_nutrition[nutrient] += nutrition.get(nutrient, 0)
                        
                        meal_breakdown.append({
                            'Meal': section,
                            'Details': meal_text,
                            'Calories (approx)': nutrition.get('Carbohydrate', 0) * 4 + 
                                               nutrition.get('Fat', 0) * 9 + 
                                               nutrition.get('Protein', 0) * 4
                        })
                
                # Store in session state
                st.session_state.user_data['nutrition_data'] = total_nutrition
                
                # Display results
                st.success(f"✅ Analyzed {len(meal_breakdown)} meals!")
                
                # Show meal breakdown
                if meal_breakdown:
                    st.markdown("### 📊 Meal Breakdown")
                    st.dataframe(pd.DataFrame(meal_breakdown), use_container_width=True)
                
                # Show nutritional summary
                st.markdown("### 🥗 Total Daily Nutrition")
                
                # Create metrics
                cols = st.columns(4)
                with cols[0]:
                    st.metric("Carbohydrates", f"{total_nutrition['Carbohydrate']:.1f}g")
                with cols[1]:
                    st.metric("Fats", f"{total_nutrition['Fat']:.1f}g")
                with cols[2]:
                    st.metric("Sodium", f"{total_nutrition['Sodium']:.1f}mg")
                with cols[3]:
                    st.metric("Sugar", f"{total_nutrition['Sugar']:.1f}g")
                
                # Nutritional chart
                nutrients_to_show = ['Carbohydrate', 'Fat', 'Sugar', 'Fiber', 'Sodium']
                values = [total_nutrition[n] for n in nutrients_to_show]
                
                fig = go.Figure(data=[
                    go.Bar(
                        name='Your Intake',
                        x=nutrients_to_show,
                        y=values,
                        marker_color=['#FF6B6B', '#4ECDC4', '#FFD166', '#06D6A0', '#118AB2']
                    )
                ])
                
                fig.update_layout(
                    title="Daily Nutrient Intake",
                    yaxis_title="Amount",
                    showlegend=False
                )
                
                st.plotly_chart(fig, use_container_width=True)
                
                # Recommendations
                st.markdown("### 💡 Quick Nutrition Tips")
                
                tips = []
                if total_nutrition['Sugar'] > 50:
                    tips.append("⚖️ **Reduce sugar intake:** Aim for less than 50g of added sugar daily")
                
                if total_nutrition['Saturated Fat'] > 20:
                    tips.append("🥑 **Choose healthy fats:** Limit saturated fats, increase unsaturated fats")
                
                if total_nutrition['Fiber'] < 25:
                    tips.append("🌿 **Increase fiber:** Add more fruits, vegetables, and whole grains")
                
                if total_nutrition['Sodium'] > 2300:
                    tips.append("🧂 **Reduce sodium:** Limit processed foods and added salt")
                
                if not tips:
                    tips.append("✅ **Good job!** Your nutrient intake looks balanced.")
                
                for tip in tips:
                    st.info(tip)
                
                # Next step button
                if st.session_state.user_data.get('medical_data'):
                    if st.button("➡️ Run Complete Health Analysis", use_container_width=True):
                        st.session_state.current_page = 'health_analysis'
                        st.rerun()
                else:
                    st.warning("Upload a medical report for complete health analysis.")
                    if st.button("📤 Go to Medical Report Upload", use_container_width=True):
                        st.session_state.current_page = 'medical_report'
                        st.rerun()

def render_health_analysis():
    st.markdown("<h2 class='sub-header'>📊 Complete Health Analysis</h2>", unsafe_allow_html=True)
    
    # Check if we have required data
    medical_data = st.session_state.user_data.get('medical_data')
    nutrition_data = st.session_state.user_data.get('nutrition_data')
    
    if not medical_data or not nutrition_data:
        st.warning("Please upload a medical report and analyze your diet first.")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("📤 Upload Medical Report", use_container_width=True):
                st.session_state.current_page = 'medical_report'
                st.rerun()
        
        with col2:
            if st.button("🍽️ Analyze Diet", use_container_width=True):
                st.session_state.current_page = 'diet_analysis'
                st.rerun()
        
        return
    
    with st.spinner("🔬 Analyzing your health data..."):
        # Run disease prediction
        predictions = predict_diseases(medical_data, nutrition_data)
        
        if predictions:
            st.success("✅ Analysis complete!")
            
            # Display risk summary
            st.markdown("### 🎯 Disease Risk Assessment")
            
            # Calculate risk counts
            high_risk = [d for d, r in predictions.items() if r['risk_level'] == 'high']
            medium_risk = [d for d, r in predictions.items() if r['risk_level'] == 'medium']
            low_risk = [d for d, r in predictions.items() if r['risk_level'] == 'low']
            
            cols = st.columns(3)
            with cols[0]:
                st.metric("High Risk", len(high_risk), delta_color="inverse")
            with cols[1]:
                st.metric("Medium Risk", len(medium_risk))
            with cols[2]:
                st.metric("Low Risk", len(low_risk))
            
            # Display predictions in tabs
            tab1, tab2 = st.tabs(["📈 Risk Dashboard", "📋 Detailed Analysis"])
            
            with tab1:
                # Create gauge charts for top risks
                st.markdown("#### Top Health Risks")
                
                # Sort by probability
                sorted_risks = sorted(predictions.items(), key=lambda x: x[1]['probability'], reverse=True)
                
                # Display top 5
                for disease, result in sorted_risks[:5]:
                    prob = result['probability'] * 100
                    
                    col1, col2 = st.columns([1, 3])
                    
                    with col1:
                        # Color based on risk
                        if result['risk_level'] == 'high':
                            color = "#e74c3c"
                            emoji = "🔴"
                        elif result['risk_level'] == 'medium':
                            color = "#f39c12"
                            emoji = "🟡"
                        else:
                            color = "#27ae60"
                            emoji = "🟢"
                        
                        st.markdown(f"""
                        <div style="text-align: center;">
                            <h1 style="color: {color}; margin: 0;">{prob:.0f}%</h1>
                            <span style="font-size: 2em;">{emoji}</span>
                        </div>
                        """, unsafe_allow_html=True)
                    
                    with col2:
                        st.markdown(f"""
                        <div class="card">
                            <h4>{disease}</h4>
                            <p><strong>Risk Level:</strong> <span class="risk-{result['risk_level']}">{result['risk_level'].upper()}</span></p>
                            <p><strong>Probability:</strong> {prob:.1f}%</p>
                        </div>
                        """, unsafe_allow_html=True)
            
            with tab2:
                # Detailed table
                st.markdown("#### Complete Risk Analysis")
                
                risk_data = []
                for disease, result in predictions.items():
                    risk_data.append({
                        'Disease': disease,
                        'Risk Level': result['risk_level'].upper(),
                        'Probability': f"{result['probability']*100:.1f}%",
                        'Prediction': result['prediction']
                    })
                
                df_risks = pd.DataFrame(risk_data)
                st.dataframe(df_risks, use_container_width=True)
            
            # Generate and display advice
            st.markdown("### 💡 Personalized Health Recommendations")
            
            advice = generate_advice(predictions, medical_data, nutrition_data, st.session_state.user_data)
            st.markdown(advice)
            
            # Next step button
            if st.button("📋 Generate Comprehensive Report", use_container_width=True):
                st.session_state.current_page = 'generate_report'
                st.rerun()

def render_generate_report():
    st.markdown("<h2 class='sub-header'>📋 Generate Health Report</h2>", unsafe_allow_html=True)
    
    # Check if we have analysis data
    if not st.session_state.user_data.get('medical_data') or not st.session_state.user_data.get('nutrition_data'):
        st.warning("Please complete the health analysis first.")
        if st.button("📊 Go to Health Analysis", use_container_width=True):
            st.session_state.current_page = 'health_analysis'
            st.rerun()
        return
    
    st.info("Generate a comprehensive health report with your analysis results.")
    
    # Report customization
    with st.expander("⚙️ Customize Report"):
        col1, col2 = st.columns(2)
        
        with col1:
            include_medical = st.checkbox("Include Medical Parameters", value=True)
            include_nutrition = st.checkbox("Include Nutrition Analysis", value=True)
        
        with col2:
            include_risks = st.checkbox("Include Risk Assessment", value=True)
            include_advice = st.checkbox("Include Recommendations", value=True)
    
    if st.button("🖨️ Generate Report", use_container_width=True):
        with st.spinner("Generating your comprehensive health report..."):
            # Get data
            user_info = st.session_state.user_data
            medical_data = user_info.get('medical_data', {})
            nutrition_data = user_info.get('nutrition_data', {})
            
            # Get predictions
            predictions = predict_diseases(medical_data, nutrition_data)
            
            # Generate report content
            report_content = []
            
            # Header
            report_content.append("# 🏥 HEALTH RISK ASSESSMENT REPORT\n")
            report_content.append(f"**Generated on:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            
            if user_info.get('name'):
                report_content.append(f"**Name:** {user_info['name']}")
            if user_info.get('age'):
                report_content.append(f"**Age:** {user_info['age']}")
            if user_info.get('gender'):
                report_content.append(f"**Gender:** {user_info['gender']}")
            
            report_content.append("\n---\n")
            
            # 1. Executive Summary
            report_content.append("## 1. EXECUTIVE SUMMARY\n")
            
            if predictions:
                high_risk_count = sum(1 for r in predictions.values() if r['risk_level'] == 'high')
                medium_risk_count = sum(1 for r in predictions.values() if r['risk_level'] == 'medium')
                
                if high_risk_count > 0:
                    report_content.append(f"⚠️ **Critical Finding:** {high_risk_count} high-risk conditions detected. Immediate attention recommended.\n")
                elif medium_risk_count > 0:
                    report_content.append(f"📊 **Attention Needed:** {medium_risk_count} areas require monitoring and lifestyle adjustments.\n")
                else:
                    report_content.append("✅ **Good News:** No major health risks detected. Continue maintaining healthy habits.\n")
            else:
                report_content.append("Health analysis completed. See detailed sections below.\n")
            
            # 2. Medical Parameters (if included)
            if include_medical and medical_data:
                report_content.append("## 2. MEDICAL PARAMETERS\n")
                for param, value in medical_data.items():
                    report_content.append(f"- **{param.replace('_', ' ').title()}:** {value}")
                report_content.append("")
            
            # 3. Nutrition Analysis (if included)
            if include_nutrition and nutrition_data:
                report_content.append("## 3. NUTRITIONAL INTAKE\n")
                for nutrient, value in nutrition_data.items():
                    report_content.append(f"- **{nutrient}:** {value:.1f}")
                report_content.append("")
            
            # 4. Risk Assessment (if included)
            if include_risks and predictions:
                report_content.append("## 4. DISEASE RISK ASSESSMENT\n")
                
                # High risk
                high_risks = [(d, r) for d, r in predictions.items() if r['risk_level'] == 'high']
                if high_risks:
                    report_content.append("### 🔴 High Risk Conditions\n")
                    for disease, result in high_risks:
                        report_content.append(f"- **{disease}:** {result['probability']*100:.1f}% probability")
                
                # Medium risk
                medium_risks = [(d, r) for d, r in predictions.items() if r['risk_level'] == 'medium']
                if medium_risks:
                    report_content.append("\n### 🟡 Medium Risk Conditions\n")
                    for disease, result in medium_risks:
                        report_content.append(f"- **{disease}:** {result['probability']*100:.1f}% probability")
                
                # Low risk
                low_risks = [(d, r) for d, r in predictions.items() if r['risk_level'] == 'low']
                if low_risks:
                    report_content.append("\n### 🟢 Low Risk Conditions\n")
                    for disease, result in low_risks:
                        report_content.append(f"- **{disease}:** {result['probability']*100:.1f}% probability")
                
                report_content.append("")
            
            # 5. Recommendations (if included)
            if include_advice:
                report_content.append("## 5. PERSONALIZED RECOMMENDATIONS\n")
                advice = generate_advice(predictions, medical_data, nutrition_data, user_info)
                # Remove markdown headers from advice for cleaner report
                advice_lines = advice.split('\n')
                for line in advice_lines:
                    if not line.startswith('#'):
                        report_content.append(line)
            
            # 6. Action Plan
            report_content.append("\n## 6. ACTION PLAN\n")
            report_content.append("1. **Immediate Actions (1-2 weeks):**")
            report_content.append("   - Review high-risk areas with healthcare provider")
            report_content.append("   - Implement dietary changes from recommendations")
            report_content.append("   - Schedule follow-up tests if recommended")
            
            report_content.append("\n2. **Short-term Goals (1-3 months):**")
            report_content.append("   - Achieve nutritional targets")
            report_content.append("   - Establish regular exercise routine")
            report_content.append("   - Monitor key health parameters")
            
            report_content.append("\n3. **Long-term Maintenance (3+ months):**")
            report_content.append("   - Maintain healthy lifestyle habits")
            report_content.append("   - Regular health check-ups")
            report_content.append("   - Continuous monitoring and adjustment")
            
            # Footer
            report_content.append("\n---\n")
            report_content.append("**Disclaimer:** This report is generated by the Health Risk Prediction Bot for informational purposes only. It is not a substitute for professional medical advice, diagnosis, or treatment. Always seek the advice of your physician or other qualified health provider with any questions you may have regarding a medical condition.")
            
            # Join report content
            full_report = "\n".join(report_content)
            
            # Display report
            st.markdown(full_report)
            
            # Download button
            report_filename = f"health_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
            if user_info.get('name'):
                report_filename = f"health_report_{user_info['name'].replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}.md"
            
            st.download_button(
                label="📥 Download Report",
                data=full_report,
                file_name=report_filename,
                mime="text/markdown"
            )

if __name__ == "__main__":
    main()