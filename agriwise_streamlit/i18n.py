"""UI translation (Hindi/Tamil) with Gemini, cached per string."""
import ast, json, os, re
from pathlib import Path
import streamlit as st
from streamlit.delta_generator import DeltaGenerator as DG
from google import genai

LANGS = {"English": "en-IN", "हिन्दी": "hi-IN", "தமிழ்": "ta-IN"}
NAMES = {"hi-IN": "Hindi", "ta-IN": "Tamil"}
HERE = Path(__file__).parent

@st.cache_resource
def _cache():
    return {}

def _translate(items, code):
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    r = client.models.generate_content(
        model="gemini-3.8-flash",
        contents=f"Translate each string into {NAMES[code]}. Keep HTML tags, markdown, numbers, links and "
                 f"scheme acronyms. Return only a JSON array, same length and order.\n{json.dumps(items)}",
        config={"response_mime_type": "application/json"})
    out = json.loads(r.text)
    if len(out) != len(items):
        raise ValueError("length mismatch")
    _cache().update({(code, k): v for k, v in zip(items, out)})

def T(s):
    code = st.session_state.get("lang", "en-IN")
    if (code == "en-IN" or not isinstance(s, str) or not re.search("[A-Za-z]{2}", s)
            or re.search("[\u0900-\u0BFF]", s) or s.lstrip().startswith("<style")):
        return s
    if (code, s) not in _cache():
        try:
            _translate([s], code)
        except Exception:
            return s
    return _cache()[(code, s)]

def _warm(code):
    """Translate the fixed app text in a few batches."""
    found = [n.value for n in ast.walk(ast.parse((HERE / "app.py").read_text(encoding="utf-8")))
             if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    for s in json.loads((HERE / "schemes.json").read_text(encoding="utf-8"))["schemes"]:
        found += [s[k] for k in ("name", "benefit", "category", "eligibility_desc", "docs", "state_note")]
    todo = [s for s in dict.fromkeys(found)
            if (" " in s or s.istitle()) and not s.lstrip().startswith("<style") and (code, s) not in _cache()]
    for i in range(0, len(todo), 40):
        try:
            _translate(todo[i:i + 40], code)
        except Exception:
            st.warning("Translation is unavailable. Check the Gemini API key.")
            return

def _wrap(fn, name):
    def inner(self, *a, **k):
        if a:
            a = (T(a[0]),) + a[1:]
        for key in ("label", "body", "help", "placeholder"):
            if key in k:
                k[key] = T(k[key])
        if name in ("radio", "selectbox"):
            k.setdefault("format_func", T)
        if name == "tabs" and a:
            a = ([T(x) for x in a[0]],) + a[1:]
        return fn(self, *a, **k)
    return inner

def setup():
    names = ("markdown title subheader write text_input number_input button form_submit_button download_button "
             "checkbox radio selectbox file_uploader metric info error warning success caption expander tabs").split()
    if not getattr(DG, "_i18n", False):
        for n in names:
            setattr(DG, n, _wrap(getattr(DG, n), n))
            setattr(st, n, getattr(st._main, n))
        DG._i18n = True
    pick = st.selectbox("🌐 Language / भाषा / மொழி", list(LANGS), key="ui_lang", format_func=str)
    st.session_state.lang = LANGS[pick]
    if st.session_state.lang != "en-IN":
        with st.spinner("..."):
            _warm(st.session_state.lang)
