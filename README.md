# 🏥 Health Risk Prediction Bot

![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=Streamlit&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.8%2B-blue?style=for-the-badge&logo=python)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Active-brightgreen?style=for-the-badge)

## 🌟 Overview

An intelligent, no-login-required health analysis system that processes medical reports and dietary information to predict disease risks and provide personalized health recommendations. The bot uses machine learning to analyze blood parameters and nutritional data, offering actionable insights for better health management.

## ✨ Features

### 🩺 **Medical Report Analysis**
- Upload PDF lab reports (Dr. Lal Path Labs, etc.)
- Automatic extraction of 25+ health parameters
- Manual parameter entry option
- Quick health insights from lab data

### 🍽️ **Diet & Nutrition Analysis**
- Log daily meals with intuitive format
- Automatic nutrition calculation from food database
- Visual nutrient breakdown charts
- Personalized dietary recommendations

### 📊 **Health Risk Assessment**
- ML-powered prediction of 10+ diseases:
  - Diabetes, Hypertension, CKD
  - Liver Cirrhosis, Hyperlipidemia
  - CAD, Gout, NAFLD
  - Osteoporosis, Metabolic Syndrome
- Visual risk dashboard with gauge charts
- Detailed probability analysis

### 💡 **Personalized Recommendations**
- Disease-specific lifestyle advice
- Nutritional guidance based on intake
- Actionable health improvement steps
- Progressive goal setting

### 📋 **Comprehensive Reporting**
- Generate detailed health reports
- Download in markdown format
- Executive summaries and action plans
- Professional formatting

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Required Python packages

### Installation

1. **Clone the repository:**
```bash
git clone <repository-url>
cd Health-Risk-Prediction-Bot
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Run the Streamlit app:**
```bash
streamlit run app.py
```

4. **Open your browser and navigate to:**
```
http://localhost:8501
```

## 📁 Project Structure

```
Health-Risk-Prediction-Bot/
├── app.py                      # Main Streamlit application
├── requirements.txt            # Python dependencies
├── README.md                   # This file
├── data/                       # Data files
│   ├── Generated_People_Data.xlsx
│   ├── disease_model_tf.keras
│   ├── scaler.pkl
│   └── disease_dataset.csv
├── ALL ITEMS/                  # Nutrition database
│   └── cleaned_merged_unique_output.xlsx
└── modules/                    # Core modules (optional)
    ├── data.py                # Food category generation
    ├── dieseasetable.py       # Synthetic data generation
    ├── train_model_tf.py      # ML model training
    └── medicalreport.py       # PDF processing logic
```

## 🎯 Usage Guide

### 1. **Home Page**
- Introduction to features
- Quick start options
- Feature overview

### 2. **Upload Medical Report**
- Upload PDF lab reports
- Automatic parameter extraction
- Manual entry option available
- View extracted health parameters

### 3. **Analyze Diet**
- Enter meals in format: "100 gm of rice, 50 gm of dal"
- Automatic nutrition calculation
- View nutritional breakdown
- Get dietary recommendations

### 4. **Health Analysis**
- Complete risk assessment
- Visual dashboard with gauge charts
- Disease probability analysis
- Personalized health advice

### 5. **Generate Report**
- Create comprehensive health report
- Customize report sections
- Download in markdown format
- Actionable recommendations

## 🔧 Configuration

### File Paths
Update these paths in `app.py` if needed:
```python
BASE_DIR = r"S:\btp"  # Change to your project directory
NUTRITION_DB_FILE = os.path.join(BASE_DIR, "ALL ITEMS", "cleaned_merged_unique_output.xlsx")
MODEL_FILE = os.path.join(BASE_DIR, "disease_model_tf.keras")
```

### Meal Format
Use this format for meal logging:
```
100 gm of rice, 50 gm of dal, 1 piece of chapati
200 gm of chicken curry, 100 gm of salad
```

### Medical Reports
Supported formats:
- Dr. Lal Path Labs PDF reports
- Any PDF with standard lab parameters
- Manual parameter entry option

## 📊 Supported Health Parameters

### Blood Tests
- Creatinine, Urea, Uric Acid
- AST, ALT, GGT, ALP
- Total/Direct/Indirect Bilirubin
- Total Protein, Albumin, Globulin
- Cholesterol (Total, HDL, LDL, VLDL)
- Triglycerides, Glucose
- Sodium, Potassium, Calcium

### Nutritional Parameters
- Carbohydrate, Fiber, Sugar
- Fat (Saturated, Unsaturated, Trans)
- Cholesterol (dietary)
- Sodium, Potassium
- Vitamin A, Calcium, Iron

## 🧠 Machine Learning Model

### Model Details
- **Architecture**: Neural Network with 3 dense layers
- **Features**: 37 health and nutrition parameters
- **Output**: 10 disease probabilities
- **Threshold**: 0.5 for risk classification

### Training Data
- Synthetic dataset with 15,000 samples
- Probabilistic disease rules
- Realistic clinical ranges
- Comorbidity modeling

### Model Files
- `disease_model_tf.keras` - Trained model
- `scaler.pkl` - Feature scaler
- `disease_dataset.csv` - Training data

## 🚦 Workflow

```mermaid
graph TD
    A[Start: Home Page] --> B[Upload Medical Report]
    B --> C[Analyze Diet]
    C --> D[Run Health Analysis]
    D --> E[Generate Report]
    E --> F[Download & Take Action]
    
    B --> G[Manual Parameter Entry]
    C --> H[Nutrition Calculation]
    D --> I[Risk Assessment]
    E --> J[Personalized Recommendations]
```

## 💡 Tips for Best Results

1. **Medical Reports**: Upload recent lab reports for accurate analysis
2. **Diet Logging**: Be specific with quantities for better nutrition calculation
3. **Regular Updates**: Update your data monthly for trend analysis
4. **Consult Professionals**: Use insights to discuss with healthcare providers
5. **Follow Recommendations**: Implement suggested lifestyle changes gradually

## 🛠️ Development

### Adding New Features
1. Fork the repository
2. Create a feature branch
3. Implement your changes
4. Test thoroughly
5. Submit a pull request

### Model Retraining
To retrain the ML model:
```bash
python modules/train_model_tf.py
```

### Data Generation
To generate synthetic training data:
```bash
python modules/dieseasetable.py
```

## 🤝 Contributing

We welcome contributions! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## ⚠️ Disclaimer

**Important**: This application is for informational purposes only and is not a substitute for professional medical advice, diagnosis, or treatment. Always seek the advice of your physician or other qualified health provider with any questions you may have regarding a medical condition.

## 📞 Support

For issues, questions, or suggestions:
- Open an issue on GitHub
- Check the documentation
- Review existing issues for solutions

## 🙏 Acknowledgments

- Built with [Streamlit](https://streamlit.io/)
- Machine learning with [TensorFlow](https://www.tensorflow.org/)
- Data visualization with [Plotly](https://plotly.com/)
- PDF processing with [PyPDF2](https://pypi.org/project/PyPDF2/)

---

**Health Risk Prediction Bot** - Your personal health assistant for smarter wellness decisions. Stay healthy! 🏥💚