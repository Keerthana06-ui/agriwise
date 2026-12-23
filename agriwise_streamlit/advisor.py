import re
from pypdf import PdfReader
from rag import retrieve

try:
    from google import genai
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False


def extract_text_from_pdf(uploaded_file) -> str:
    reader = PdfReader(uploaded_file)
    pages_text = []
    for page in reader.pages:
        text = page.extract_text()
        if text:
            pages_text.append(text)
    return "\n".join(pages_text)


def rule_based_crop_analysis(pdf_text: str, user_question: str = "") -> str:
    text_lower = pdf_text.lower()
    insights = []

    # Detect Soil pH
    ph_match = re.search(r"ph\s*[:=-]?\s*(\d+(?:\.\d+)?)", text_lower)
    if ph_match:
        ph_val = float(ph_match.group(1))
        if ph_val < 6.0:
            insights.append(f"**Soil pH ({ph_val} - Acidic):** Apply agricultural lime (dolomite or calcite) to raise pH closer to 6.5. Ideal for acid-tolerant crops like tea, potato, or rice.")
        elif ph_val > 7.8:
            insights.append(f"**Soil pH ({ph_val} - Alkaline):** Incorporate gypsum and organic compost/green manure to improve nutrient availability and lower alkalinity.")
        else:
            insights.append(f"**Soil pH ({ph_val} - Optimal):** Your soil pH is well-balanced for most field and horticultural crops.")

    # Detect Nutrients (N, P, K)
    if "nitrogen" in text_lower or re.search(r"\bn\b\s*[:=-]", text_lower):
        insights.append("**Nitrogen (N):** Apply nitrogenous fertilizers (Urea/Neem-coated Urea) in split doses during vegetative growth to prevent leaching.")
    if "phosphorus" in text_lower or "phosphorous" in text_lower or re.search(r"\bp\b\s*[:=-]", text_lower):
        insights.append("**Phosphorus (P):** Apply basal dose (DAP or SSP) near the root zone during sowing for strong root establishment and flowering.")
    if "potassium" in text_lower or "potash" in text_lower or re.search(r"\bk\b\s*[:=-]", text_lower):
        insights.append("**Potassium (K):** Use Muriate of Potash (MOP) or organic potash to strengthen stems, improve drought resistance, and boost grain/fruit quality.")

    # Detect Crop Mentions
    crop_tips = {
        "rice": "Maintain 2–5 cm standing water during transplanting and tillering; drain field 10 days before harvest.",
        "paddy": "Ensure proper spacing (20×15 cm) and monitor for stem borer and leaf folder.",
        "wheat": "Irrigate at Crown Root Initiation (CRI) stage (~21 days after sowing) and flowering stage.",
        "cotton": "Monitor regularly for pink bollworm; use pheromone traps and ensure good drainage.",
        "tomato": "Stake plants early, use drip irrigation to reduce fungal blight, and ensure calcium supply to prevent blossom-end rot.",
        "banana": "Ensure consistent moisture with drip fertigation and mulch around the base to conserve water.",
        "sugarcane": "Apply organic trash mulching and schedule earthing-up to prevent lodging.",
        "maize": "Avoid waterlogging at knee-high stage; apply top-dressing of nitrogen before tasseling.",
        "groundnut": "Apply gypsum at pegging stage (40–45 days) for better pod filling.",
        "coconut": "Practice basin irrigation and apply green leaf manure/coir pith compost to retain soil moisture.",
    }
    matched_crops = [f"**{crop.title()}:** {tip}" for crop, tip in crop_tips.items() if crop in text_lower]

    # Detect Pests / Diseases
    pest_flags = []
    for term in ["blight", "rust", "mildew", "wilt", "aphid", "bollworm", "borer", "mites", "fungus", "rot"]:
        if term in text_lower:
            pest_flags.append(term.title())

    response = ["### 📋 Crop & Soil Analysis Summary"]
    if insights:
        response.append("#### 🧪 Soil & Nutrient Recommendations")
        response.extend([f"- {item}" for item in insights])
    if matched_crops:
        response.append("\n#### 🌾 Detected Crop Cultivation Advice")
        response.extend([f"- {item}" for item in matched_crops])
    if pest_flags:
        response.append("\n#### 🛡️ Pest & Disease Alerts Found in PDF")
        response.append(
            f"- Detected mentions of: **{', '.join(pest_flags)}**. "
            "Use Integrated Pest Management (IPM): remove infected debris, maintain field sanitation, "
            "apply neem oil (3–5 ml/L) as a preventive spray, and consult your local Krishi Vigyan Kendra (KVK) before chemical sprays."
        )
    if not insights and not matched_crops and not pest_flags:
        response.append(
            "- We extracted text from your PDF, but did not find standard soil metrics (pH, N/P/K) or major crop keywords. "
            "Ensure the PDF is a searchable text document (not a scanned image) or enter a Gemini API key in the sidebar for deeper AI analysis."
        )

    response.append("\n#### 💧 General Best Practices")
    response.append("- Test soil every 2–3 years and apply organic compost/FYM before sowing.")
    response.append("- Adopt drip or sprinkler irrigation to conserve water and improve fertilizer efficiency.")

    if user_question:
        response.append(f'\n> **Note on your question** (*"{user_question}"*): For specific Q&A beyond the summary above, enter a Gemini API key in the sidebar to enable full AI chat over your PDF.')

    return "\n".join(response)


def analyze_pdf_with_ai(pdf_text: str, user_question: str, api_key: str, lang: str = "en-IN") -> str:
    if not api_key or not HAS_GENAI:
        return rule_based_crop_analysis(pdf_text, user_question)

    try:
        client = genai.Client(api_key=api_key)
        hits, method = retrieve(pdf_text, user_question, client)
        context = "\n\n".join(f"[Chunk {n}]\n{c}" for n, c in hits)
        prompt = (
            "You are an expert Indian agricultural advisor. Answer using the retrieved crop/soil PDF chunks "
            "below. If they do not contain something, say so. Using them, "
            "and provide clear, actionable, step-by-step growing advice (soil management, irrigation, "
            "fertilizer schedule, pest control, and expected precautions).\n\n"
            f"Retrieved Context:\n{context}\n\n"
            f"Farmer's Question: {user_question if user_question else 'Give complete growing advice based on this PDF.'}"
        )
        prompt += f"\nReply entirely in {dict([('hi-IN', 'Hindi'), ('ta-IN', 'Tamil')]).get(lang, 'English')}."
        resp = client.models.generate_content(
            model="gemini-3.8-flash",
            contents=prompt
        )
        used = ", ".join(str(n) for n, _ in hits)
        return f"{resp.text}\n\n*Sources: PDF chunks {used} ({method})*"
    except Exception as e:
        fallback = rule_based_crop_analysis(pdf_text, user_question)
        return f"*AI call failed ({e}). Showing built-in analysis instead:*\n\n{fallback}"
