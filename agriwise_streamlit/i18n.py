"""Hindi and Tamil screen text, built in: no translation service or API key."""
import re
import pandas as pd
import streamlit as st
from streamlit.delta_generator import DeltaGenerator as DG

LANGS = {"English": "en-IN", "हिन्दी": "hi-IN", "தமிழ்": "ta-IN"}
TABLE = """
Login|लॉगिन|உள்நுழை
Register / Sign Up|पंजीकरण|பதிவு செய்
Farmer Login|किसान लॉगिन|விவசாயி உள்நுழைவு
New Farmer Registration Form|नया किसान पंजीकरण|புதிய விவசாயி பதிவு
Smart Crop Advisory Bot & Government Scheme Portal for Farmers|किसानों के लिए स्मार्ट फसल सलाह और सरकारी योजना पोर्टल|விவசாயிகளுக்கான பயிர் ஆலோசனை & அரசுத் திட்ட தளம்
Username|उपयोगकर्ता नाम|பயனர் பெயர்
Password|पासवर्ड|கடவுச்சொல்
Confirm Password|पासवर्ड दोबारा लिखें|கடவுச்சொல்லை உறுதிசெய்
Create Account|खाता बनाएँ|கணக்கை உருவாக்கு
Full Name|पूरा नाम|முழுப் பெயர்
Email Address|ईमेल पता|மின்னஞ்சல்
Mobile Number|मोबाइल नंबर|கைபேசி எண்
State|राज्य|மாநிலம்
District|ज़िला|மாவட்டம்
Land Size (in Acres)|भूमि (एकड़)|நிலம் (ஏக்கர்)
Land Size (Acres)|भूमि (एकड़)|நிலம் (ஏக்கர்)
Primary Soil Type|मिट्टी का प्रकार|மண் வகை
Soil Type|मिट्टी का प्रकार|மண் வகை
Ownership Type|स्वामित्व|உரிமை வகை
Loamy|दोमट|வண்டல் கலந்த மண்
Black Soil (Regur)|काली मिट्टी|கரிசல் மண்
Red Soil|लाल मिट्टी|செம்மண்
Alluvial|जलोढ़|வண்டல் மண்
Clay|चिकनी|களிமண்
Sandy|रेतीली|மணல்
Not Sure|पता नहीं|தெரியவில்லை
Landowner|भूमि मालिक|நில உரிமையாளர்
Tenant / Sharecropper|किरायेदार / बटाईदार|குத்தகைதாரர்
Please enter both username and password|उपयोगकर्ता नाम और पासवर्ड लिखें|பயனர் பெயரையும் கடவுச்சொல்லையும் உள்ளிடவும்
Please fill out all required fields (*)|सभी ज़रूरी जानकारी भरें|தேவையான அனைத்தையும் நிரப்பவும்
Passwords do not match|पासवर्ड मेल नहीं खाते|கடவுச்சொற்கள் பொருந்தவில்லை
Password must be at least 6 characters long|पासवर्ड कम से कम 6 अक्षर का हो|கடவுச்சொல் குறைந்தது 6 எழுத்துகள்
Invalid username or password. Please try again or register|गलत नाम या पासवर्ड|தவறான பெயர் அல்லது கடவுச்சொல்
Navigation|मेनू|பட்டி
Home|होम|முகப்பு
Crop Advisory Bot|फसल सलाह बॉट|பயிர் ஆலோசனை
Government Schemes|सरकारी योजनाएँ|அரசுத் திட்டங்கள்
My Profile|मेरी प्रोफ़ाइल|என் சுயவிவரம்
Farmer Profile|किसान प्रोफ़ाइल|விவசாயி சுயவிவரம்
Logout|लॉगआउट|வெளியேறு
Registered Land|पंजीकृत भूमि|பதிவு செய்த நிலம்
Farmer Category|किसान श्रेणी|விவசாயி வகை
Active Season|मौजूदा मौसम|நடப்பு பருவம்
Rabi / Winter 2026|रबी / सर्दी 2026|ரபி / குளிர்காலம் 2026
Acres|एकड़|ஏக்கர்
Platform Features|सुविधाएँ|வசதிகள்
Crop Advisory PDF Bot|फसल सलाह PDF बॉट|பயிர் ஆலோசனை PDF
Upload your soil health report, crop guide, or agricultural PDF. The bot analyzes the document and provides tailored growing, fertilizer, irrigation, and pest-control advice|मिट्टी रिपोर्ट या कृषि PDF अपलोड करें। बॉट खेती, खाद, सिंचाई और कीट नियंत्रण की सलाह देता है|மண் அறிக்கை அல்லது வேளாண் PDF பதிவேற்றவும். சாகுபடி, உரம், நீர்ப்பாசனம், பூச்சிக் கட்டுப்பாடு ஆலோசனை கிடைக்கும்
Open Crop Advisory Bot|फसल सलाह खोलें|பயிர் ஆலோசனையைத் திற
Government Schemes Eligibility|सरकारी योजना पात्रता|அரசுத் திட்டத் தகுதி
Check which Central Government schemes (PM-KISAN, PMFBY, KCC, Soil Health Card, Maandhan, PMKSY) you qualify for along with required documents and official links|जानें कि आप किन केंद्रीय योजनाओं के पात्र हैं, दस्तावेज़ और आधिकारिक लिंक सहित|எந்த மத்திய அரசுத் திட்டங்களுக்கு நீங்கள் தகுதியானவர் என அறியவும்
Check Eligible Schemes|पात्र योजनाएँ देखें|தகுதியான திட்டங்களைப் பார்
Seasonal Crop & Fertilizer Planner|मौसमी फसल और खाद योजना|பருவ பயிர் & உரத் திட்டம்
Stage|चरण|கட்டம்
Recommended Action|क्या करें|செய்ய வேண்டியது
Irrigation Tip|सिंचाई सुझाव|நீர்ப்பாசனக் குறிப்பு
Land Preparation|खेत की तैयारी|நிலம் தயாரித்தல்
Sowing & Basal|बुवाई और आधार खाद|விதைப்பு & அடியுரம்
Vegetative Growth|वानस्पतिक वृद्धि|வளர்ச்சிப் பருவம்
Flowering / Fruiting|फूल / फल|பூக்கும் / காய்க்கும் பருவம்
Harvesting|कटाई|அறுவடை
Deep ploughing + add FYM/Compost (5–10 tonnes/acre)|गहरी जुताई + गोबर खाद (5–10 टन/एकड़)|ஆழ உழவு + தொழு உரம் (5–10 டன்/ஏக்கர்)
Seed treatment + Basal NPK (DAP/SSP + Potash)|बीज उपचार + आधार NPK|விதை நேர்த்தி + அடியுரம் NPK
First top dressing (Nitrogen/Urea) + Weed management|पहली यूरिया खुराक + खरपतवार नियंत्रण|முதல் மேலுரம் (யூரியா) + களை நீக்கம்
Foliar spray (Micronutrients) + Pest scouting via IPM|सूक्ष्म पोषक छिड़काव + कीट निगरानी|நுண்ணூட்டத் தெளிப்பு + பூச்சிக் கண்காணிப்பு
Pre-sowing light irrigation if dry|सूखा हो तो बुवाई से पहले हल्की सिंचाई|உலர்ந்திருந்தால் விதைப்புக்கு முன் லேசான பாசனம்
Light irrigation for even germination|समान अंकुरण के लिए हल्की सिंचाई|சீரான முளைப்புக்கு லேசான பாசனம்
Maintain optimal root-zone moisture|जड़ों में नमी बनाए रखें|வேர்ப்பகுதி ஈரத்தைப் பராமரிக்கவும்
Critical stage — avoid water stress|अहम चरण: पानी की कमी न हो|முக்கியக் கட்டம்: நீர்ப் பற்றாக்குறை கூடாது
Keep field dry for easy harvesting|कटाई के लिए खेत सूखा रखें|அறுவடைக்கு வயலை உலர வைக்கவும்
Upload Crop Info / Soil Report PDF|फसल / मिट्टी रिपोर्ट PDF अपलोड करें|பயிர் / மண் அறிக்கை PDF பதிவேற்றவும்
Download Sample PDF|नमूना PDF डाउनलोड करें|மாதிரி PDF பதிவிறக்கு
Voice Language & Hands-Free Question|आवाज़ से सवाल पूछें|குரல் வழிக் கேள்வி
Choose Voice & Read-Aloud Language|आवाज़ की भाषा चुनें|குரல் மொழியைத் தேர்ந்தெடுக்கவும்
Ask a specific question about the crop (optional — or paste your voice transcript above)|फसल के बारे में सवाल पूछें (वैकल्पिक)|பயிர் பற்றிய கேள்வி (விருப்பம்)
Analyze PDF & Get Growing Advice|PDF जाँचें और सलाह पाएँ|PDF ஆய்வு செய்து ஆலோசனை பெறு
Reading and analyzing PDF|PDF पढ़ा जा रहा है|PDF படிக்கப்படுகிறது
Generating crop advisory|सलाह तैयार हो रही है|ஆலோசனை தயாராகிறது
View Extracted PDF Text Preview|PDF का पाठ देखें|PDF உரையைப் பார்
Read Aloud|पढ़कर सुनाएँ|சத்தமாகப் படி
Government Schemes Eligibility Checker|सरकारी योजना पात्रता जाँच|அரசுத் திட்டத் தகுதிச் சோதனை
State / UT|राज्य / केंद्र शासित प्रदेश|மாநிலம் / யூனியன் பிரதேசம்
Your Age|आपकी उम्र|உங்கள் வயது
Do you have cultivable land in your name|क्या खेती की ज़मीन आपके नाम है|உங்கள் பெயரில் விவசாய நிலம் உள்ளதா
Yes|हाँ|ஆம்
No (Tenant/Sharecropper)|नहीं (किरायेदार/बटाईदार)|இல்லை (குத்தகைதாரர்)
Interested in drip/sprinkler irrigation subsidy|ड्रिप/स्प्रिंकलर सब्सिडी चाहिए|சொட்டு/தெளிப்பு நீர் மானியம் வேண்டும்
Growing a notified crop for the current season|इस मौसम में अधिसूचित फसल उगा रहे हैं|இப்பருவத்தில் அறிவிக்கப்பட்ட பயிர் செய்கிறேன்
Any family member paid income tax last year|परिवार में किसी ने पिछले साल आयकर दिया|குடும்பத்தில் யாராவது சென்ற ஆண்டு வருமான வரி கட்டினர்
Serving/retired govt employee or pension ≥ ₹10,000/mo|सरकारी कर्मचारी या पेंशन ≥ ₹10,000/माह|அரசு ஊழியர் அல்லது ஓய்வூதியம் ≥ ₹10,000/மாதம்
Already enrolled in NPS / ESIC / EPFO|NPS / ESIC / EPFO में पहले से नामांकित|NPS / ESIC / EPFO இல் ஏற்கனவே உள்ளேன்
Aadhaar eKYC & bank seeding completed|आधार eKYC और बैंक लिंक पूरा है|ஆதார் eKYC & வங்கி இணைப்பு முடிந்தது
Check My Eligibility|मेरी पात्रता जाँचें|என் தகுதியைச் சோதி
All|सभी|அனைத்தும்
Filter by Category|श्रेणी चुनें|வகைப்படி வடிகட்டு
Filter by Status|स्थिति चुनें|நிலைப்படி வடிகட்டு
Eligible|पात्र|தகுதியானவர்
Needs Verification|सत्यापन ज़रूरी|சரிபார்ப்பு தேவை
Not Eligible|पात्र नहीं|தகுதியில்லை
Benefit|लाभ|பயன்
Eligibility|पात्रता|தகுதி
Documents Required|ज़रूरी दस्तावेज़|தேவையான ஆவணங்கள்
Why / Why Not|क्यों / क्यों नहीं|ஏன் / ஏன் இல்லை
Official Portal|आधिकारिक पोर्टल|அதிகாரப்பூர்வ தளம்
Download Summary (CSV)|सारांश डाउनलोड करें (CSV)|சுருக்கத்தைப் பதிவிறக்கு (CSV)
"""
D = {p[0]: {"hi-IN": p[1], "ta-IN": p[2]} for p in (row.split("|") for row in TABLE.strip().splitlines())}
PREFIX = {"Welcome,": ("स्वागत है,", "வரவேற்கிறோம்,"), "Logged in as": ("लॉगिन:", "உள்நுழைந்தவர்:")}
NAMES = ("markdown title subheader header write text_input text_area number_input button form_submit_button "
         "download_button checkbox radio selectbox file_uploader metric info error warning success caption "
         "expander tabs dataframe").split()

def T(s):
    code = st.session_state.get("lang", "en-IN")
    if isinstance(s, pd.DataFrame) and code != "en-IN":
        return pd.DataFrame({T(c): [T(v) for v in s[c]] for c in s.columns})
    if code == "en-IN" or not isinstance(s, str) or s.lstrip().startswith("<style"):
        return s
    parts = re.split(r"(<[^>]+>|\n|\*\*)", s)
    for i in range(0, len(parts), 2):
        core = re.sub(r"^[^A-Za-z]+|[\s:*.!?]+$", "", parts[i])
        if core in D:
            parts[i] = parts[i].replace(core, D[core][code])
        else:
            for en, (hi, ta) in PREFIX.items():
                parts[i] = parts[i].replace(en, hi if code == "hi-IN" else ta)
    return "".join(parts)

def _wrap(fn, name):
    def inner(*a, **k):
        skip = 0 if name == "spinner" else 1  # a[0] is self on widgets
        a = list(a)
        for i in range(skip, len(a) if name in ("write", "metric") else min(len(a), skip + 1)):
            a[i] = [T(x) for x in a[i]] if name == "tabs" else T(a[i])
        for key in ("label", "body", "value", "help", "placeholder", "text", "data"):
            if key in k and isinstance(k[key], (str, pd.DataFrame)) and not (name == "download_button" and key == "data"):
                k[key] = T(k[key])
        if name in ("radio", "selectbox"):
            k.setdefault("format_func", T)
        return fn(*a, **k)
    return inner

def setup():
    # Always wrap the originals, so an updated file takes effect.
    if not hasattr(DG, "_orig"):
        DG._orig = {n: getattr(DG, n) for n in NAMES if hasattr(DG, n)}
        st._orig_spinner = st.spinner
    for n, fn in DG._orig.items():
        setattr(DG, n, _wrap(fn, n))
        setattr(st, n, getattr(st._main, n))
    st.spinner = _wrap(st._orig_spinner, "spinner")
    pick = st.selectbox("🌐 Language / भाषा / மொழி", list(LANGS), key="ui_lang", format_func=str)
    st.session_state.lang = LANGS[pick]
