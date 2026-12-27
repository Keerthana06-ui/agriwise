"""UI translation (Hindi/Tamil) with Google Translate (no API key), cached per string."""
import ast, json, re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import streamlit as st
from streamlit.delta_generator import DeltaGenerator as DG
from deep_translator import GoogleTranslator

LANGS = {"English": "en-IN", "हिन्दी": "hi-IN", "தமிழ்": "ta-IN"}
HERE = Path(__file__).parent

@st.cache_resource
def _cache():
    return {}

def _translate(cache, code, s):
    """Translate the text between HTML tags and line breaks, keeping the layout."""
    try:
        tr = GoogleTranslator(source="en", target=code[:2])
        parts = re.split(r"(<[^>]+>|\n)", s)
        for i in range(0, len(parts), 2):
            text = parts[i].strip()
            if re.search("[A-Za-z]{2}", text):
                parts[i] = parts[i].replace(text, tr.translate(text) or text)
        cache[(code, s)] = "".join(parts)
        return True
    except Exception:
        return False

def T(s):
    code = st.session_state.get("lang", "en-IN")
    if (code == "en-IN" or not isinstance(s, str) or not re.search("[A-Za-z]{2}", s)
            or re.search("[\u0900-\u0BFF]", s) or s.lstrip().startswith("<style")):
        return s
    cache = _cache()
    if (code, s) not in cache:
        _translate(cache, code, s)
    return cache.get((code, s), s)

def _warm(code):
    """Translate the fixed app text in a few batches."""
    found = [n.value for n in ast.walk(ast.parse((HERE / "app.py").read_text(encoding="utf-8")))
             if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    for s in json.loads((HERE / "schemes.json").read_text(encoding="utf-8"))["schemes"]:
        found += [s[k] for k in ("name", "benefit", "category", "eligibility_desc", "docs", "state_note")]
    todo = [s for s in dict.fromkeys(found)
            if (" " in s or s.istitle()) and not s.lstrip().startswith("<style") and (code, s) not in _cache()]
    cache = _cache()
    with ThreadPoolExecutor(max_workers=4) as pool:
        done = list(pool.map(lambda s: _translate(cache, code, s), todo))
    if todo and not any(done):
        st.warning("Translation service is unavailable. Please reload in a minute.")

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
