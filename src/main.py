"""
main.py — ALM | Deep Learning Audio Language Model
Run: streamlit run src/main.py
"""
import os, sys, io, base64, threading, textwrap, hashlib, json
import numpy as np
import streamlit as st
from dotenv import load_dotenv
from groq import Groq, APIConnectionError
from gtts import gTTS
try:
    import sounddevice as sd
except Exception as e:
    sd = None
    print(f"[Mic] sounddevice unavailable: {e}")

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from encoder      import transcribe_audio, load_audio_from_bytes
from adapter      import build_llm_context
from actions      import execute_action
from firebase_auth import load_firebase_config, render_firebase_auth
from browser_audio import render_browser_audio_recorder
from mcp_workflow import MCPWorkflow, build_workflow_context
from music_module import play_song, stop_music, is_music_playing, get_current_song
from rag_engine import get_rag_context, reload_rag_index
from styles       import get_css

load_dotenv()

def get_config_value(key: str, default: str = "") -> str:
    value = os.getenv(key)
    if value:
        return value
    try:
        return str(st.secrets.get(key, default))
    except Exception:
        return default


GROQ_API_KEY = get_config_value("GROQ_API_KEY")
LLM_MODEL    = get_config_value("LLM_MODEL", "openai/gpt-oss-20b")
SAMPLE_RATE  = int(get_config_value("SAMPLE_RATE", "16000"))
LLM_DISPLAY  = LLM_MODEL.split("/")[-1]

if not GROQ_API_KEY:
    st.error("Add GROQ_API_KEY to .env"); st.stop()

groq_client = Groq(api_key=GROQ_API_KEY)

INTRO_MSG = (
    "Hey! I am ALM, your Deep Learning Audio Language Model. "
    "I can understand both your speech and background sounds at the same time. "
    "Try saying: Play a song, ask me anything, or say stop music anytime!"
)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# LANGUAGE MAPS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LANG_KEYWORDS = {
    "hi": ["hai","hain","kya","kaise","aur","nahi","main","tum","aap","bolo","sun","theek","bol","karo","kar","karo","chahiye","mujhe","hoga","tha","thi"],
    "mr": ["ahe","mala","majha","sang","chal","thik","tumi","aapan","kay","kasa","nahi","aahe","ka","kuthe","bola","sangto","aahe"],
    "gu": ["che","shu","kem","tame","mane","nathi","karvo","aav","jao","karo"],
    "ta": ["enna","epadi","naan","neenga","illai","sollu","vaango","pongo","iru"],
    "te": ["emi","ela","nenu","meeru","ledu","cheppu","raa","velli","cheyyi"],
    "kn": ["enu","hegide","nanu","neevu","illa","heli","baa","hogi","madi"],
    "ml": ["entha","engane","njan","ningal","alla","para","vaa","poo","cheyu"],
    "bn": ["ki","kemon","ami","tumi","na","bolo","aso","jao","koro"],
    "pa": ["ki","kive","main","tusi","nahi","dasso","aao","jao","karo"],
}
LANG_SCRIPT = {
    "hi": ["है","हैं","का","की","के","में","और","यह","वह","नहीं","मैं","तुम","आप","क्या","कैसे","बोलो","करो","चलाओ","बजाओ","रोको","सुनो","मुझे","हो","था","थी"],
    "mr": ["आहे","आहेत","मला","तुम्ही","आपण","काय","कसे","सांग","नाही","मी","माझे","बोल","चल","ये","जा","कर","हे","ते","कुठे"],
    "gu": ["છે","નથી","શું","ગુજરાત","મારे","તમे","કરો","આવો","જાઓ","બોલો"],
    "ta": ["இல்லை","தமிழ்","என்ன","எப்படி","நான்","நீங்கள்","சொல்லு","வாங்க","போங்க"],
    "te": ["తెలుగు","ఏమిటి","ఎలా","నేను","మీరు","చెప్పు","రా","వెళ్ళు","చేయి"],
    "bn": ["বাংলা","কি","কেন","আমি","তুমি","আপনি","বলো","আসো","যাও","করো"],
    "kn": ["ಕನ್ನಡ","ಏನು","ಹೇಗೆ","ನಾನು","ನೀವು","ಹೇಳು","ಬಾ","ಹೋಗು","ಮಾಡು"],
    "ml": ["മലയാളം","എന്ത്","ഞാൻ","നിങ്ങൾ","പറ","വാ","പോ","ചെയ്യ്"],
    "pa": ["ਪੰਜਾਬੀ","ਕੀ","ਕਿਵੇਂ","ਮੈਂ","ਤੁਸੀਂ","ਦੱਸੋ","ਆਓ","ਜਾਓ","ਕਰੋ"],
}
LANG_NAMES = {
    "hi":"Hindi 🇮🇳","mr":"Marathi 🇮🇳","gu":"Gujarati 🇮🇳","ta":"Tamil 🇮🇳",
    "te":"Telugu 🇮🇳","bn":"Bengali 🇮🇳","kn":"Kannada 🇮🇳","ml":"Malayalam 🇮🇳",
    "pa":"Punjabi 🇮🇳","en":"English 🌐",
}
GTTS_LANG_MAP = {
    "hi":"hi","mr":"mr","gu":"gu","ta":"ta",
    "te":"te","bn":"bn","kn":"kn","ml":"ml","pa":"pa","en":"en",
}

LANG_OVERRIDE_OPTIONS = {
    "Auto-detect": "auto",
    "English": "en",
    "Hindi": "hi",
    "Marathi": "mr",
    "Gujarati": "gu",
    "Tamil": "ta",
    "Telugu": "te",
    "Bengali": "bn",
    "Kannada": "kn",
    "Malayalam": "ml",
    "Punjabi": "pa",
}

SUPPORTED_LANGS = {"hi","mr","gu","ta","te","bn","kn","ml","pa"}

WHISPER_TO_LANG = {
    "hi":"hi","mr":"mr","gu":"gu","ta":"ta","te":"te",
    "bn":"bn","kn":"kn","ml":"ml","pa":"pa",
    "ur":"hi","ne":"hi","si":"hi","en":"en","english":"en",
    "hindi":"hi","marathi":"mr","gujarati":"gu","tamil":"ta","telugu":"te",
    "bengali":"bn","kannada":"kn","malayalam":"ml","punjabi":"pa",
}

SCRIPT_RANGES = {
    "ta": [(0x0B80, 0x0BFF)],
    "te": [(0x0C00, 0x0C7F)],
    "kn": [(0x0C80, 0x0CFF)],
    "ml": [(0x0D00, 0x0D7F)],
    "bn": [(0x0980, 0x09FF)],
    "pa": [(0x0A00, 0x0A7F)],
    "gu": [(0x0A80, 0x0AFF)],
    "dev": [(0x0900, 0x097F)],
    "arabic": [(0x0600, 0x06FF)],
}

# ── Whisper writes ALL Indian langs in Devanagari ────────────────────────────
# These are unique words per language that appear even in Devanagari transcription
DEVANAGARI_LANG_PATTERNS = {
    "gu": ["छो","माटे","करवा","तयार","मागो","तमें","तमे","अमे","केम","छे",
           "नथी","आवो","खूब","खरेखर","भाशा","शू","वाद","हुँ","माँ","छो"],
    "mr": ["आहे","आहेत","मला","माझे","आपण","काय","कसे","नाही","सांग",
           "कुठे","होते","करतो","बोलतो","येतो","जातो","आला","गेला","मराठी","गाणं","लाव","लावा"],
    "hi": ["है","हैं","हूँ","हूं","मैं","तुम","आप","क्या","कैसे","नहीं",
           "बोलो","करो","हिंदी","यहाँ","वहाँ","कहाँ","मुझे","गाना","बजाओ","बताओ"],
    "pa": ["ਪੰਜਾਬੀ","ਕੀ","ਮੈਂ","ਤੁਸੀਂ","हां जी","ਹਾਂ","सत श्री","पंजाबी"],
    "bn": ["বাংলা","আমি","তুমি","আপনি","বলো","বাংলা"],
}

# Whisper may output Hindi/Marathi-like speech in Urdu/Arabic script. The app
# does not support Urdu as a response language, so classify these into the
# closest supported Indian language instead of falling back to English.
ARABIC_SCRIPT_LANG_PATTERNS = {
    "mr": ["منجے", "मन्जे", "آئی", "اائی"],
    "hi": ["ہے", "ہیں", "کیا", "کیسے", "میں", "نہیں", "آپ", "تم", "مجھے"],
    "pa": ["تسی", "مینوں", "کیدا", "کiven", "دسو"],
}

def detect_language(text: str) -> str:
    """
    3-layer language detector:
    Layer 1 — Unicode script ranges (100% accurate for Tamil/Telugu/Kannada/Malayalam/Bengali/Punjabi/Gujarati)
    Layer 2 — Native script word patterns (handles Devanagari overlap between Hindi/Marathi/Gujarati)
    Layer 3 — Romanized keyword fallback (for typed transliterated text)
    Also uses Whisper ISO code as a tiebreaker.
    """
    if not text:
        return "en"

    arabic_chars = sum(1 for ch in text if 0x0600 <= ord(ch) <= 0x06FF)
    if arabic_chars >= 2:
        arabic_scores = {
            lang: sum(1 for p in pats if p in text)
            for lang, pats in ARABIC_SCRIPT_LANG_PATTERNS.items()
        }
        best_lang = max(arabic_scores, key=arabic_scores.get)
        if arabic_scores[best_lang] > 0:
            print(f"[LangDetect] Arabic-script Whisper output -> {best_lang} scores={arabic_scores}")
            return best_lang
        print("[LangDetect] Arabic-script Whisper output -> hi fallback")
        return "hi"

    # ── Layer 1: Unicode script ranges — unambiguous ──────────────────────────
    local_script_ranges = {
        **{k: v for k, v in SCRIPT_RANGES.items() if k not in ("dev", "arabic")},
        "hi": SCRIPT_RANGES["dev"],                          # Devanagari (also Mr/Ne)
        "mr": SCRIPT_RANGES["dev"],                          # Devanagari (shared)
    }
    counts = {lang: 0 for lang in local_script_ranges}
    for ch in text:
        cp = ord(ch)
        for lang, ranges in local_script_ranges.items():
            if any(lo <= cp <= hi for lo, hi in ranges):
                counts[lang] += 1

    # Non-Devanagari scripts → direct match
    non_dev = {l: c for l, c in counts.items() if l not in ("hi","mr") and c >= 2}
    if non_dev:
        best = max(non_dev, key=non_dev.get)
        print(f"[LangDetect] Script={best} chars={non_dev[best]}")
        return best

    # ── Layer 2: Native script word patterns ──────────────────────────────────
    lang_scores = {}
    t = text

    # Native script keywords per language
    NATIVE_PATTERNS = {
        "hi": ["है","हैं","हूँ","हूं","मैं","तुम","आप","क्या","कैसे","नहीं","यहाँ","वहाँ","हिंदी","करो","बोलो","मुझे","गाना","बजाओ","बताओ"],
        "mr": ["आहे","आहेत","मला","माझे","आपण","काय","कसे","नाही","सांग","मराठी","कुठे","होते",
            "तुम्ही","करा","करतो","बोलतो","येतो","जातो","आला","गेला","आपण","बघा","ये","जा",
            "काम","घर","पाणी","जेवण","उद्या","आज","काल","सांगतो","विचारतो","गाणं","लाव","लावा"],
        "gu": ["છे","નથી","શું","ગુજ","હું","તમe","અમe","કેમ","ઠીક","આવો","ગુજરાત"],
        "ta": ["இல்லை","தமிழ்","என்ன","எப்படி","நான்","நீங்கள்","சொல்லு","வாங்க"],
        "te": ["తెలుగు","ఏమిటి","ఎలా","నేను","మీరు","చెప్పు","లేదు"],
        "bn": ["বাংলা","আমি","তুমি","আপনি","বলো","কি","কেন"],
        "kn": ["ಕನ್ನಡ","ಏನು","ಹೇಗೆ","ನಾನು","ನೀವు","ಹೇಳು","ಇಲ್ಲ"],
        "ml": ["മലയാളം","എന്ത്","ഞാൻ","നിങ്ങൾ","പറ","ഇല്ല"],
        "pa": ["ਪੰਜਾਬੀ","ਕੀ","ਕਿਵੇਂ","ਮੈਂ","ਤੁਸੀਂ","ਦੱਸੋ","ਨਹੀਂ"],
    }
    for lang, pats in NATIVE_PATTERNS.items():
        lang_scores[lang] = sum(1 for p in pats if p in t)

    # Also DEVANAGARI_LANG_PATTERNS for Mr/Hi disambiguation
    for lang, pats in DEVANAGARI_LANG_PATTERNS.items():
        lang_scores[lang] = lang_scores.get(lang,0) + sum(1 for p in pats if p in t)

    # ── Layer 3: Romanized keywords ───────────────────────────────────────────
    tl = text.lower()
    for lang, words in LANG_KEYWORDS.items():
        lang_scores[lang] = lang_scores.get(lang,0) + sum(
            1 for w in words if f" {w} " in f" {tl} ")

    if lang_scores:
        ranked = sorted(lang_scores.items(), key=lambda item: item[1], reverse=True)
        best_lang, best_score = ranked[0]
        second_score = ranked[1][1] if len(ranked) > 1 else 0
        has_indic_script = any(0x0900 <= ord(ch) <= 0x0D7F for ch in text)

        # Single romanized keywords collide across Indian languages, so require
        # stronger evidence unless the transcript already contains Indic script.
        confident_native = has_indic_script and best_score >= 2 and best_score > second_score
        confident_romanized = best_score >= 2 and best_score > second_score
        if confident_native or confident_romanized:
            print(f"[LangDetect] Pattern={best_lang} score={best_score} all={lang_scores}")
            return best_lang

        print(f"[LangDetect] Low confidence scores={lang_scores}; deferring to Whisper/default")

    print("[LangDetect] Defaulting to English")
    return "en"


def detect_script_family(text: str) -> str:
    if not text:
        return "none"

    counts = {lang: 0 for lang in SCRIPT_RANGES}
    for ch in text:
        cp = ord(ch)
        for lang, ranges in SCRIPT_RANGES.items():
            if any(lo <= cp <= hi for lo, hi in ranges):
                counts[lang] += 1

    best_lang = max(counts, key=counts.get)
    return best_lang if counts[best_lang] >= 2 else "none"


def resolve_language(transcript: str, whisper_raw: str, lang_override: str = "auto"):
    if lang_override and lang_override != "auto":
        return lang_override, {
            "override": lang_override,
            "text": "skipped",
            "script": "skipped",
            "whisper": "skipped",
            "reason": "manual_override",
        }

    text_lang = detect_language(transcript)
    script_lang = detect_script_family(transcript)
    whisper_lang = WHISPER_TO_LANG.get((whisper_raw or "en").lower().strip(), "en")

    reason = "default_en"
    final_lang = "en"

    # Exact native scripts are reliable for typed text and for Whisper output
    # when the ASR language agrees. Tamil/Telugu are special-cased because
    # Whisper sometimes writes the wrong Dravidian script while detecting the
    # spoken language correctly.
    exact_script_langs = {"gu","bn","kn","ml","pa"}
    if script_lang in exact_script_langs:
        final_lang = script_lang
        reason = "exact_script"
    elif script_lang in {"ta","te"}:
        if text_lang == script_lang:
            final_lang = script_lang
            reason = "dravidian_script_text_agree"
        elif whisper_lang in {"ta","te"}:
            final_lang = whisper_lang
            reason = "dravidian_whisper_over_script"
        else:
            final_lang = script_lang
            reason = "dravidian_script"
    elif script_lang == "arabic":
        final_lang = text_lang if text_lang != "en" else (whisper_lang if whisper_lang in SUPPORTED_LANGS else "hi")
        reason = "arabic_script_supported_fallback"
    elif script_lang == "dev":
        # Devanagari is shared by Hindi and Marathi, so use lexical evidence
        # first, then Whisper as a tiebreaker.
        if text_lang in {"hi","mr"}:
            final_lang = text_lang
            reason = "devanagari_lexical"
        elif whisper_lang in {"hi","mr"}:
            final_lang = whisper_lang
            reason = "devanagari_whisper_tiebreak"
        else:
            final_lang = "hi"
            reason = "devanagari_hi_fallback"
    elif text_lang in SUPPORTED_LANGS:
        final_lang = text_lang
        reason = "romanized_or_keyword"
    elif whisper_lang in SUPPORTED_LANGS:
        final_lang = whisper_lang
        reason = "whisper_supported"

    debug = {
        "override": lang_override,
        "text": text_lang,
        "script": script_lang,
        "whisper": whisper_lang,
        "reason": reason,
    }
    return final_lang, debug


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# LLM
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def query_llm(context_str: str, lang: str = "en") -> str:
    LANG_FULL = {
        "hi": "Hindi",  "mr": "Marathi",   "gu": "Gujarati",
        "ta": "Tamil",  "te": "Telugu",    "bn": "Bengali",
        "kn": "Kannada","ml": "Malayalam", "pa": "Punjabi", "en": "English",
    }
    LANG_EXAMPLE = {
        "hi": "नमस्ते! मैं आपकी मदद कर सकता हूं।",
        "mr": "नमस्कार! मी तुम्हाला मदत करू शकतो.",
        "gu": "નમસ્તે! હું તમને મદદ કરી શકું છું.",
        "ta": "வணக்கம்! நான் உங்களுக்கு உதவ முடியும்.",
        "te": "నమస్కారం! నేను మీకు సహాయం చేయగలను.",
        "bn": "নমস্কার! আমি আপনাকে সাহায্য করতে পারি।",
        "kn": "ನಮಸ್ಕಾರ! ನಾನು ನಿಮಗೆ ಸಹಾಯ ಮಾಡಬಲ್ಲೆ.",
        "ml": "നമസ്കാരം! ഞാൻ നിങ്ങളെ സഹായിക്കാം.",
        "pa": "ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ! ਮੈਂ ਤੁਹਾਡੀ ਮਦਦ ਕਰ ਸਕਦਾ ਹਾਂ।",
    }
    lang_name = LANG_FULL.get(lang, "English")
    example   = LANG_EXAMPLE.get(lang, "")

    if lang == "en":
        system_msg = (
            "You are ALM, a friendly and smart audio AI assistant. "
            "Read the user message carefully and give a DIRECT, RELEVANT answer to exactly what they asked. "
            "Do NOT give generic responses. Answer the specific question. "
            "Be natural, warm, conversational — like a helpful friend. 2-3 sentences max. "
            "If user wants music: Playing [song] for you. "
            "If user says stop music: Stopping music. "
            "For calculator: Opening calculator. "
            "For Google: Searching Google for [query]."
        )
    else:
        system_msg = (
            f"You are ALM, a friendly and smart audio AI assistant. "
            f"The user is speaking {lang_name}. "
            f"RULE 1: YOU MUST REPLY ONLY IN {lang_name.upper()} SCRIPT — NO ENGLISH AT ALL. "
            f"RULE 2: Read the user message carefully and give a DIRECT answer to exactly what they said. "
            f"RULE 3: Be natural and warm like a helpful friend, not robotic. "
            f"RULE 4: Do NOT give generic canned responses — respond to the actual content. "
            f"Example of correct language format: '{example}' "
            f"2-3 sentences max in {lang_name}."
        )

    messages = [
        {"role": "system", "content": system_msg},
        {"role": "user",   "content": context_str},
    ]
    # Assistant prefix trick — forces the model to continue in correct language
    if lang != "en" and example:
        messages.append({"role": "assistant", "content": example[:8]})

    try:
        r = groq_client.chat.completions.create(
            model=LLM_MODEL,
            messages=messages,
            temperature=0.7,
            max_tokens=300,
        )
        reply = r.choices[0].message.content.strip()
    except APIConnectionError as e:
        print(f"[LLM] Groq connection error: {e}")
        fallback_replies = {
            "en": "I can hear you, but I can't reach the Groq service right now. Please try again in a moment.",
            "hi": "मैं आपकी बात समझ रहा हूँ, लेकिन अभी Groq सेवा से कनेक्ट नहीं हो पा रहा हूँ। कृपया थोड़ी देर में फिर प्रयास करें।",
            "mr": "मी तुमचं बोलणं समजतोय, पण आत्ता Groq सेवेशी कनेक्ट होत नाहीये. कृपया थोड्या वेळाने पुन्हा प्रयत्न करा.",
            "gu": "હું તમારી વાત સમજી રહ્યો છું, પરંતુ અત્યારે Groq સેવા સાથે કનેક્ટ થઈ શકતો નથી. કૃપા કરીને થોડીવાર પછી ફરી પ્રયત્ન કરો.",
            "ta": "நான் உங்கள் பேச்சை புரிந்துகொள்கிறேன், ஆனால் இப்போது Groq சேவையுடன் இணைக்க முடியவில்லை. கொஞ்சம் நேரம் கழித்து மீண்டும் முயற்சிக்கவும்.",
            "te": "నేను మీ మాట అర్థం చేసుకుంటున్నాను, కానీ ఇప్పుడు Groq సేవకు కనెక్ట్ కావడం లేదు. కొద్దిసేపటి తర్వాత మళ్లీ ప్రయత్నించండి.",
            "bn": "আমি আপনার কথা বুঝতে পারছি, কিন্তু এখন Groq পরিষেবার সাথে সংযোগ করা যাচ্ছে না। একটু পরে আবার চেষ্টা করুন।",
            "kn": "ನಾನು ನಿಮ್ಮ ಮಾತನ್ನು ಅರ್ಥಮಾಡಿಕೊಂಡಿದ್ದೇನೆ, ಆದರೆ ಈಗ Groq ಸೇವೆಗೆ ಸಂಪರ್ಕಿಸಲು ಆಗುತ್ತಿಲ್ಲ. ಸ್ವಲ್ಪ ಸಮಯದ ನಂತರ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
            "ml": "ഞാൻ നിങ്ങളുടെ কথা മനസ്സിലാക്കുന്നു, പക്ഷേ ഇപ്പോൾ Groq സേവനവുമായി ബന്ധപ്പെടാൻ കഴിയുന്നില്ല. കുറച്ച് കഴിഞ്ഞ് വീണ്ടും ശ്രമിക്കുക.",
            "pa": "ਮੈਂ ਤੁਹਾਡੀ ਗੱਲ ਸਮਝ ਰਿਹਾ ਹਾਂ, ਪਰ ਇਸ ਵੇਲੇ Groq ਸੇਵਾ ਨਾਲ ਕਨੈਕਟ ਨਹੀਂ ਹੋ ਸਕਦਾ। ਕਿਰਪਾ ਕਰਕੇ ਥੋੜ੍ਹੀ ਦੇਰ ਬਾਅਦ ਫਿਰ ਕੋਸ਼ਿਸ਼ ਕਰੋ।",
        }
        return fallback_replies.get(lang, fallback_replies["en"])
    except Exception as e:
        print(f"[LLM] Unexpected Groq error: {e}")
        return "I hit a temporary AI response error. Please try again."
    # If prefix was added, it may be duplicated — clean it
    if lang != "en" and example and reply.startswith(example[:8]):
        reply = reply  # keep as is, prefix is part of reply now

    # Safety: if still English despite instruction, retry with bigger model
    if lang != "en" and reply and all(ord(c) < 128 for c in reply if c.isalpha()):
        print(f"[LLM] Still English, retrying with llama-3.3-70b...")
        try:
            r2 = groq_client.chat.completions.create(
                model="openai/gpt-oss-120b",
                messages=[
                    {"role": "system", "content": system_msg},
                    {"role": "user",   "content": context_str},
                    {"role": "assistant", "content": example[:8] if example else ""},
                ],
                temperature=0.5,
                max_tokens=300,
            )
            reply = r2.choices[0].message.content.strip()
        except Exception as e:
            print(f"[LLM] Retry model failed: {e}")

    print(f"[LLM] lang={lang} | reply={reply[:80]}")
    return reply


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# AUDIO PREPROCESSING
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def preprocess_audio(audio_data: np.ndarray) -> np.ndarray:
    if audio_data is None or len(audio_data) == 0:
        return audio_data
    audio = audio_data.astype(np.float32)
    audio = audio - np.mean(audio)
    rms = float(np.sqrt(np.mean(audio ** 2)))
    target_rms = 0.035
    if rms > 1e-6:
        gain = min(4.0, target_rms / rms)
        audio = audio * gain
    max_vol = np.max(np.abs(audio))
    if max_vol > 0.98:
        audio = audio * (0.98 / max_vol)
    return audio


def trim_speech_by_energy(audio_data: np.ndarray, frame_size: int = 512) -> np.ndarray:
    if audio_data is None or len(audio_data) == 0:
        return audio_data

    audio = audio_data.astype(np.float32)
    if len(audio) < frame_size:
        return audio

    frames = [
        audio[i:i + frame_size]
        for i in range(0, len(audio) - frame_size + 1, frame_size)
    ]
    rms_values = np.array(
        [float(np.sqrt(np.mean(frame ** 2))) for frame in frames],
        dtype=np.float32,
    )
    if rms_values.size == 0:
        return audio

    noise_floor = float(np.percentile(rms_values, 20))
    speech_threshold = max(noise_floor * 1.8, 0.0035)
    speech_frames = np.flatnonzero(rms_values > speech_threshold)
    if speech_frames.size == 0:
        return audio

    pad_frames = max(1, int(0.25 * SAMPLE_RATE / frame_size))
    start_frame = max(0, int(speech_frames[0]) - pad_frames)
    end_frame = min(len(frames), int(speech_frames[-1]) + pad_frames + 1)
    return audio[start_frame * frame_size:min(len(audio), end_frame * frame_size)]


def has_voice_energy(audio_data: np.ndarray, frame_size: int = 512) -> bool:
    if audio_data is None or len(audio_data) < frame_size:
        return False

    audio = audio_data.astype(np.float32)
    frames = [
        audio[i:i + frame_size]
        for i in range(0, len(audio) - frame_size + 1, frame_size)
    ]
    rms_values = np.array(
        [float(np.sqrt(np.mean(frame ** 2))) for frame in frames],
        dtype=np.float32,
    )
    if rms_values.size == 0:
        return False

    noise_floor = float(np.percentile(rms_values, 20))
    active_threshold = max(noise_floor * 1.8, 0.0035)
    active_ratio = float(np.mean(rms_values > active_threshold))
    peak_rms = float(np.max(rms_values))
    return active_ratio >= 0.08 and peak_rms >= active_threshold * 1.2


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TTS — Windows speakers directly, Chrome cannot block this
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# ── Edge TTS voice map — natural neural voices (like Gemini/Alexa) ──────────
EDGE_VOICE_MAP = {
    "en": "en-IN-NeerjaNeural",       # English India — natural Indian English
    "hi": "hi-IN-SwaraNeural",        # Hindi — female, very natural
    "mr": "mr-IN-AarohiNeural",       # Marathi — female
    "ta": "ta-IN-PallaviNeural",      # Tamil — female
    "te": "te-IN-ShrutiNeural",       # Telugu — female
    "gu": "gu-IN-DhwaniNeural",       # Gujarati — female
    "bn": "bn-IN-TanishaaNeural",     # Bengali — female
    "kn": "kn-IN-SapnaNeural",        # Kannada — female
    "ml": "ml-IN-SobhanaNeural",      # Malayalam — female
    "pa": "pa-IN-Ojaswi",             # Punjabi
}

def _play_audio_file(tmp_path: str):
    """Play audio file via VLC subprocess — bypasses browser completely."""
    import subprocess, os
    vlc_paths = [
        r"C:\Program Files\VideoLAN\VLC\vlc.exe",
        r"C:\Program Files (x86)\VideoLAN\VLC\vlc.exe",
        "vlc",
    ]
    for vp in vlc_paths:
        if os.path.exists(vp) or vp == "vlc":
            subprocess.run(
                [vp, "--intf", "dummy", "--play-and-exit", tmp_path],
                timeout=60, capture_output=True
            )
            return
    # Fallback: PowerShell
    ps = f"""
Add-Type -AssemblyName presentationCore
$mp = New-Object System.Windows.Media.MediaPlayer
$mp.Open([System.Uri]'{tmp_path}')
$mp.Play()
Start-Sleep -Seconds 8
$mp.Stop()
"""
    subprocess.run(["powershell", "-Command", ps], timeout=60, capture_output=True)

def _tts_edge(text: str, lang: str):
    """
    Edge TTS — Microsoft neural voices, completely FREE, sounds like Gemini.
    Supports all 9 Indian languages with natural pronunciation.
    """
    import tempfile, os, asyncio
    voice    = EDGE_VOICE_MAP.get(lang, "hi-IN-SwaraNeural")
    tmp_path = None
    try:
        import edge_tts
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
        tmp.close()
        tmp_path = tmp.name

        # edge_tts is async — run it
        async def _synthesize():
            communicate = edge_tts.Communicate(text, voice)
            await communicate.save(tmp_path)

        asyncio.run(_synthesize())
        print(f"[TTS-EDGE] {voice} -> {tmp_path}")
        _play_audio_file(tmp_path)
        print(f"[TTS-EDGE] Done speaking in {lang}")

    except Exception as e:
        print(f"[TTS-EDGE] Failed ({e}), falling back to gTTS...")
        _tts_gtts(text, lang)
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try: os.unlink(tmp_path)
            except: pass

def _tts_gtts(text: str, lang: str):
    """Fallback: gTTS if Edge TTS fails."""
    import tempfile, os
    from gtts import gTTS
    tts_lang = GTTS_LANG_MAP.get(lang, "hi")
    tmp_path = None
    try:
        obj = gTTS(text=text, lang=tts_lang, slow=False)
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
        obj.save(tmp.name); tmp.close()
        tmp_path = tmp.name
        print(f"[TTS-GTTS] {lang} -> {tmp_path}")
        _play_audio_file(tmp_path)
    except Exception as e:
        print(f"[TTS-GTTS] Failed: {e}")
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try: os.unlink(tmp_path)
            except: pass

def play_tts(text: str, lang: str = "en"):
    """
    Edge TTS for ALL languages — neural voices, sounds like Gemini.
    Plays through PC speakers via VLC. Chrome cannot block this.
    """
    clean = text.replace("**","").replace("*","").strip()
    if not clean:
        return
    print(f"[TTS] lang={lang} | {clean[:60]}...")
    _tts_edge(clean, lang)   # blocking — waits until audio finishes


def synthesize_tts_bytes(text: str, lang: str = "en") -> tuple[bytes | None, str]:
    """Return spoken audio bytes for browser playback."""
    clean = text.replace("**", "").replace("*", "").strip()
    if not clean:
        return None, "audio/mpeg"

    import tempfile, os, asyncio

    voice = EDGE_VOICE_MAP.get(lang, "hi-IN-SwaraNeural")
    tmp_path = None
    try:
        import edge_tts
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
        tmp.close()
        tmp_path = tmp.name

        async def _synthesize():
            communicate = edge_tts.Communicate(clean, voice)
            await communicate.save(tmp_path)

        asyncio.run(_synthesize())
        with open(tmp_path, "rb") as f:
            return f.read(), "audio/mpeg"
    except Exception:
        try:
            from gtts import gTTS
            tts_lang = GTTS_LANG_MAP.get(lang, "hi")
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
            tmp.close()
            tmp_path = tmp.name
            gTTS(text=clean, lang=tts_lang, slow=False).save(tmp_path)
            with open(tmp_path, "rb") as f:
                return f.read(), "audio/mpeg"
        except Exception as e:
            print(f"[TTS] Browser synthesis failed: {e}")
            return None, "audio/mpeg"
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except Exception:
                pass


def queue_browser_speech(text: str, lang: str = "en"):
    audio_bytes, mime_type = synthesize_tts_bytes(text, lang)
    if audio_bytes:
        st.session_state.pending_voice_audio = audio_bytes
        st.session_state.pending_voice_mime = mime_type


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# RECORDING — Smart auto-stop like Gemini (no fixed timer)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def record_audio(duration: int = 30) -> np.ndarray:
    """
    Records until user stops speaking — just like Gemini/Google Assistant.
    - Waits for speech to begin
    - Auto-stops quickly after speech ends
    - Max 30s safety cap
    """
    if sd is None:
        raise RuntimeError("Microphone recording is unavailable on this server.")

    CHUNK          = 512
    CALIBRATE_SECS = 0.25
    SILENCE_SECS   = 0.75
    MIN_SPEECH_SECS = 0.35
    TAIL_SECS      = 0.18
    MAX_SECS       = min(max(duration, 3), 30)

    chunks         = []
    speech_started = False
    silent_chunks  = 0
    speech_chunks  = 0
    rms_history    = []
    noise_floor    = None
    speech_rms     = 0.010
    silence_rms    = 0.005
    calibrate_chunks = max(1, int(CALIBRATE_SECS * SAMPLE_RATE / CHUNK))
    silence_limit  = int(SILENCE_SECS * SAMPLE_RATE / CHUNK)
    min_speech_chunks = max(1, int(MIN_SPEECH_SECS * SAMPLE_RATE / CHUNK))
    tail_chunks = max(1, int(TAIL_SECS * SAMPLE_RATE / CHUNK))
    max_chunks     = int(MAX_SECS * SAMPLE_RATE / CHUNK)

    print("[Mic] Listening - speak after the indicator appears; auto-stops after speech...")

    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1,
                        dtype="float32", blocksize=CHUNK) as stream:
        for idx in range(max_chunks):
            chunk, _ = stream.read(CHUNK)
            chunk    = chunk.flatten()
            rms      = float(np.sqrt(np.mean(chunk ** 2)))
            rms_history.append(rms)
            chunks.append(chunk)

            if idx < calibrate_chunks:
                if len(chunks) > int(0.4 * SAMPLE_RATE / CHUNK):
                    chunks.pop(0)
                continue
            elif noise_floor is None:
                calibration = rms_history[:calibrate_chunks]
                noise_floor = float(np.percentile(calibration, 80)) if calibration else 0.0
                speech_rms = max(0.006, noise_floor * 2.2)
                silence_rms = max(0.0035, noise_floor * 1.35)
                print(f"[Mic] Ready - noise={noise_floor:.4f}, speech={speech_rms:.4f}, silence={silence_rms:.4f}")

            if not speech_started:
                if rms > speech_rms:
                    speech_started = True
                    silent_chunks  = 0
                    speech_chunks  = 1
                    print(f"[Mic] Speech detected - noise={noise_floor:.4f}, threshold={speech_rms:.4f}")
                else:
                    # Keep only a short pre-roll before speech starts.
                    if len(chunks) > int(0.25 * SAMPLE_RATE / CHUNK):
                        chunks.pop(0)
            else:
                if rms < silence_rms:
                    silent_chunks += 1
                    if speech_chunks >= min_speech_chunks and silent_chunks >= silence_limit:
                        if tail_chunks > 0 and silent_chunks > tail_chunks:
                            chunks = chunks[:-max(0, silent_chunks - tail_chunks)]
                        print("[Mic] Silence detected - stopping.")
                        break
                else:
                    silent_chunks = 0
                    speech_chunks += 1

    if not chunks:
        return np.zeros(SAMPLE_RATE, dtype=np.float32)

    audio = np.concatenate(chunks)
    if not speech_started:
        print("[Mic] No voice detected in recording window.")
        return np.zeros(SAMPLE_RATE, dtype=np.float32)
    return audio.astype(np.float32)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MUSIC INTENT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def detect_music_intent(text: str):
    """
    Detect music play/stop intent in ALL Indian languages.
    Handles: English, Hindi, Marathi, Gujarati, Tamil, Telugu,
             Bengali, Kannada, Malayalam, Punjabi
    """
    t    = text.lower().strip()
    orig = text.strip()

    # ── STOP keywords (all languages) ────────────────────────────────────────
    stop_keywords = [
        # English
        "stop music","stop song","pause music","stop playing","mute",
        # Hindi
        "बंद करो","बंद कर","रोको","बंद","संगीत बंद","गाना बंद",
        # Marathi
        "थांबव","बंद कर","संगीत थांबव","गाणे थांबव",
        # Gujarati
        "બંધ કરો","બંધ કર","ગીત બંધ","સંગીત બંધ","અટकाओ",
        # Tamil
        "நிறுத்து","நிறுத்தவும்","பாடல் நிறுத்து",
        # Telugu
        "ఆపు","ఆపండి","పాట ఆపు","సంగీతం ఆపు",
        # Bengali
        "থামো","বন্ধ করো","গান থামাও",
        # Kannada
        "ನಿಲ್ಲಿಸು","ಸಂಗೀತ ನಿಲ್ಲಿಸು","ಹಾಡು ನಿಲ್ಲಿಸು",
        # Malayalam
        "നിർത്തൂ","പാട്ട് നിർത്തൂ","സംഗീതം നിർത്തൂ",
        # Punjabi
        "ਰੋਕੋ","ਬੰਦ ਕਰੋ","ਗੀਤ ਬੰਦ",
    ]
    if any(k in t for k in stop_keywords) or any(k in orig for k in stop_keywords):
        return "STOP"

    # ── PLAY trigger keywords (all languages) ─────────────────────────────────
    play_triggers = [
        # English
        "play ","play song","play music","put on","listen to",
        # Hindi — "bajao X", "X chalao", "X laga do", "X suno"
        "बजाओ","चलाओ","लगाओ","सुनाओ","गाना लगा","गाना बजा","गाना चला",
        "गाना सुना","song बजाओ","music चलाओ",
        # Marathi — "lav X", "X lav", "gana lav"
        "लाव","गाणे लाव","गाणे चालू","संगीत लाव","लावा",
        # Gujarati — "gao X", "X vagado", "geet vagao"
        "વગાડો","ગીત વગાડ","ગીત ચલાવ","સંગીત વગ","ગાઓ","વગાડ",
        "vagado","vagao","geet","gao",
        # Tamil
        "பாடல் போடு","பாட்டு போடு","இசை போடு","play பண்ணு","பாட்டு",
        # Telugu
        "పాట వేయి","సంగీతం వేయి","పాడు","play చేయి",
        # Bengali
        "গান চালাও","গান বাজাও","গান শোনাও","music চালাও",
        # Kannada
        "ಹಾಡು ಹಾಕು","ಸಂಗೀತ ಹಾಕು","ಹಾಡು ಹಾಡು","play ಮಾಡು",
        # Malayalam
        "പാട്ട് വേണം","പാട്ട് ഇടൂ","സംഗീതം ഇടൂ","play ചെയ്യൂ",
        # Punjabi
        "ਗਾਣਾ ਲਾਓ","ਗੀਤ ਲਾਓ","ਸੰਗੀਤ ਚਲਾਓ","ਗਾਣਾ ਵਜਾਓ",
    ]

    # ── Song name extraction keywords (what comes AFTER the trigger) ──────────
    extract_after = [
        # English
        "listen to ","put on ","play song ","play music ","play ",
        # Hindi
        "बजाओ ","चलाओ ","लगाओ ","सुनाओ ","गाना लगा ","गाना बजा ","गाना चला ",
        # Marathi
        "लाव ","गाणे लाव ","लावा ",
        # Gujarati
        "વગાડો ","ગીત વગાડ ","ગીત ","vagado ","geet ",
        # Tamil
        "பாட்டு ","பாடல் ",
        # Telugu
        "పాట ","సంగీతం ",
        # Bengali
        "গান ","music ",
        # Kannada
        "ಹಾಡು ",
        # Malayalam
        "പാട്ട് ",
        # Punjabi
        "ਗਾਣਾ ","ਗੀਤ ",
    ]

    has_play_trigger = any(k in t for k in play_triggers) or any(k in orig for k in play_triggers)

    if has_play_trigger:
        # Try to extract song name after trigger keyword
        for kw in extract_after:
            kw_lower = kw.lower()
            if kw_lower in t:
                idx  = t.index(kw_lower) + len(kw_lower)
                song = orig[idx:idx+80].split(".")[0].split(",")[0].strip()
                if song and len(song) > 1:
                    print(f"[Music] Detected song: '{song}' via trigger: '{kw.strip()}'")
                    return song

        # Trigger found but no song name extracted → play top songs
        return "top songs"

    return None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# BACKGROUND SOUND DISPLAY — better labels
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
RULE_ICONS = {
    "speech_only":    "🎤 Speech",
    "alarm_or_siren": "🚨 Alarm/Siren",
    "crying":         "😢 Crying",
    "laughter":       "😄 Laughter",
    "noisy_env":      "🔊 Noisy Environment",
    "silence":        "🔇 Silence",
}

# YAMNet labels to skip (too generic / always present with speech)
YAMNET_SKIP = {
    "Speech","Male speech","Female speech","Child speech",
    "Narration","Conversation","Babbling","Speech synthesizer"
}

def build_event_display(rule_events: list, yamnet_events: list) -> str:
    # yamnet_events can be list of strings OR list of (name, pct) tuples
    """Merge rule-based + YAMNet into clean display string."""
    parts = []

    # Rule-based first
    for e in rule_events:
        if e != "speech_only":
            parts.append(RULE_ICONS.get(e, f"🎧 {e}"))

    # YAMNet — skip speech labels, add unique ones
    seen = set(parts)
    for y in yamnet_events:
        if y in YAMNET_SKIP:
            continue
        label = f"🎧 {y}"
        if label not in seen:
            parts.append(label)
            seen.add(label)

    # If nothing detected except speech
    if not parts:
        return "🎤 Speech only"

    return " · ".join(parts)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MAIN PIPELINE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def run_pipeline(audio_data, text_q: str, lang_override: str = "auto"):
    transcript     = text_q.strip()
    encoder_output = None
    analysis       = None
    workflow       = MCPWorkflow()
    workflow.add(
        "input_capture",
        "ok",
        "Received microphone audio." if audio_data is not None else "Received typed text.",
    )

    if audio_data is not None:
        raw_audio      = audio_data.astype(np.float32)
        if not has_voice_energy(raw_audio) and not transcript:
            workflow.add("voice_gate", "blocked", "No clear voice energy detected.")
            analysis = {
                "speech": "",
                "events": "No clear voice energy",
                "context": "silent",
                "yamnet_scored": [],
                "ctx_color": "#8888ff",
                "debug": "voice_energy_gate_failed",
                "mcp_workflow": workflow.as_list(),
            }
            return None, None, analysis, None, "en"
        speech_audio   = preprocess_audio(trim_speech_by_energy(raw_audio))
        encoder_output = transcribe_audio(speech_audio, analysis_audio=raw_audio)
        workflow.add("audio_encoder", "ok", "Whisper transcription and acoustic analysis completed.")

        if encoder_output:
            transcript    = encoder_output.get("transcript", "") or transcript
            acoustic      = encoder_output.get("acoustic", {})
            rule_events   = acoustic.get("events", ["speech_only"])
            yamnet_events = acoustic.get("yamnet_events", [])
            context       = acoustic.get("context", "normal")

            event_display  = build_event_display(rule_events, yamnet_events)
            yamnet_scored  = acoustic.get("yamnet_scored", [])

            analysis = {
                "speech":         transcript,
                "events":         event_display,
                "context":        context,
                "yamnet_scored":  yamnet_scored,
                "ctx_color": {
                    "emergency":"#ff3333","distressed":"#ffaa00",
                    "cheerful":"#00ffaa","noisy":"#ffdd00",
                    "normal":"#00e5ff","silent":"#8888ff"
                }.get(context, "#00e5ff"),
            }

    if not transcript:
        return None, None, None, None, "en"

    whisper_raw  = str((encoder_output or {}).get("language","en") or "en").lower().strip()
    lang, lang_debug = resolve_language(transcript, whisper_raw, lang_override)
    workflow.add("language_resolver", "ok", f"Resolved response language as {lang}.")

    print(f"[Pipeline] lang={lang_debug} final={lang} | '{transcript[:50]}'")
    if analysis is not None:
        analysis["language_debug"] = (
            f"override={lang_debug['override']}, text={lang_debug['text']}, "
            f"script={lang_debug['script']}, whisper={lang_debug['whisper']}, "
            f"reason={lang_debug['reason']}, final={lang}"
        )
        analysis["mcp_workflow"] = workflow.as_list()

    # Emergency detection
    yamnet = (encoder_output or {}).get("acoustic", {}).get("yamnet_events", [])
    is_emg = (analysis and analysis.get("context") == "emergency") or \
             any(w in str(yamnet).lower() for w in ["siren","alarm","ambulance","police","emergency","fire engine"])
    if is_emg:
        msg = {
            "en": "🚨 Emergency sound detected! Please check your surroundings immediately.",
            "hi": "🚨 आपातकालीन आवाज आई है! कृपया तुरंत आसपास देखें।",
            "mr": "🚨 आपत्कालीन आवाज आली आहे! कृपया आसपास तपासा.",
            "gu": "🚨 કટોકટીનો અવાજ આવ્યો! કૃપા કરીને આસપાસ જુઓ.",
            "ta": "🚨 அவசரகால ஒலி கண்டறியப்பட்டது! உடனே சுற்றும் முத்தும் பாருங்கள்.",
            "te": "🚨 అత్యవసర శబ్దం గుర్తించబడింది! దయచేసి చుట్టూ చూడండి.",
            "kn": "🚨 ತುರ್ತು ಶಬ್ದ ಪತ್ತೆಯಾಗಿದೆ! ದಯವಿಟ್ಟು ಸುತ್ತ ನೋಡಿ.",
            "ml": "🚨 അടിയന്തര ശബ്ദം കണ്ടെത്തി! ദയവായി ചുറ്റും നോക്കൂ.",
            "bn": "🚨 জরুরি শব্দ শনাক্ত হয়েছে! অনুগ্রহ করে চারপাশে দেখুন।",
            "pa": "🚨 ਐਮਰਜੈਂਸੀ ਆਵਾਜ਼ ਆਈ ਹੈ! ਕਿਰਪਾ ਕਰਕੇ ਆਲੇ-ਦੁਆਲੇ ਦੇਖੋ।",
        }.get(lang, "🚨 Emergency sound detected! Please check surroundings.")
        return transcript, msg, analysis, None, lang

    # Music fast-path
    music_intent = detect_music_intent(transcript)
    if music_intent == "STOP":
        stop_music()
        msg = {
            "hi":"संगीत बंद किया! ⏹","mr":"संगीत थांबवले! ⏹","en":"Music stopped! ⏹",
            "gu":"સંગીત બંધ કર્યું! ⏹","ta":"இசை நிறுத்தப்பட்டது! ⏹",
            "te":"సంగీతం ఆపారు! ⏹","kn":"ಸಂಗೀತ ನಿಲ್ಲಿಸಲಾಗಿದೆ! ⏹",
            "ml":"സംഗീതം നിർത്തി! ⏹","bn":"গান থামানো হয়েছে! ⏹","pa":"ਗੀਤ ਬੰਦ ਕੀਤਾ! ⏹",
        }.get(lang,"Music stopped! ⏹")
        return transcript, msg, analysis, "⏹ Music stopped", lang
    elif music_intent:
        play_msg = {
            "hi": f"{music_intent} बजा रहा हूँ! 🎵",
            "mr": f"{music_intent} लावत आहे! 🎵",
            "gu": f"{music_intent} વગાડું છું! 🎵",
            "ta": f"{music_intent} இசைக்கிறேன்! 🎵",
            "te": f"{music_intent} వేస్తున్నాను! 🎵",
            "kn": f"{music_intent} ಹಾಕುತ್ತಿದ್ದೇನೆ! 🎵",
            "ml": f"{music_intent} ഇടുകയാണ്! 🎵",
            "bn": f"{music_intent} চালাচ্ছি! 🎵",
            "pa": f"{music_intent} ਵਜਾ ਰਿਹਾ ਹਾਂ! 🎵",
            "en": f"Playing {music_intent} for you! 🎵",
        }.get(lang, f"Playing {music_intent} for you! 🎵")
        return transcript, play_msg, analysis, play_song(music_intent), lang

    # LLM
    if encoder_output:
        ac = encoder_output.get("acoustic", {})
        context_str = (
            f"[USER TRANSCRIPT]\n{transcript}\n\n"
            f"[ENVIRONMENT]\nSounds: {analysis['events'] if analysis else 'normal'}\n"
            f"Context: {ac.get('context','normal')}"
        )
    else:
        context_str = f"[USER TRANSCRIPT]\n{transcript}"

    rag_block, rag_matches = get_rag_context(transcript)
    if rag_block:
        workflow.add("rag_retrieval", "ok", f"Retrieved {len(rag_matches)} local knowledge snippet(s).")
        context_str = f"{context_str}\n\n{rag_block}"
    else:
        workflow.add("rag_retrieval", "skipped", "No relevant local knowledge matched.")

    context_str = f"{context_str}\n\n{build_workflow_context(workflow.as_list())}"
    reply         = query_llm(context_str, lang)
    workflow.add("llm_generation", "ok", f"Generated response with {LLM_MODEL}.")
    action_result = execute_action(reply)
    workflow.add(
        "action_router",
        "ok" if action_result else "skipped",
        "Executed assistant action." if action_result else "No external action required.",
    )
    mi = detect_music_intent(reply)
    if mi and mi != "STOP":
        action_result = play_song(mi)
    elif "stopping music" in (reply or "").lower():
        stop_music()

    if analysis is None:
        analysis = {
            "speech": transcript,
            "events": "Typed input",
            "context": "normal",
            "yamnet_scored": [],
            "ctx_color": "#00e5ff",
        }
    analysis["rag_matches"] = rag_matches
    analysis["mcp_workflow"] = workflow.as_list()

    return transcript, reply, analysis, action_result, lang




# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SESSION STATE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
for k, v in [("history",[]),("audio_data",None),("auto_trigger",False),
             ("introduced",False),("sm_open",True),("autospeak",True),
             ("page","chat"),("lang_override","auto"),("auth_user",None),
             ("auth_error",""),("last_auth_event_id",""),
             ("last_browser_audio_sig",""),
             ("browser_audio_error",""),("browser_audio_recording",False),
             ("pending_voice_audio",None),("pending_voice_mime","audio/mpeg")]:
    if k not in st.session_state:
        st.session_state[k] = v

st.set_page_config(page_title="ALM - Audio Language Model",
                   page_icon="🎙", layout="wide",
                   initial_sidebar_state="collapsed")
st.markdown(get_css(), unsafe_allow_html=True)


import streamlit.components.v1 as stc

music_playing = is_music_playing()
song_name     = get_current_song() if music_playing else ""
sm_open       = st.session_state.sm_open
page          = st.session_state.page
firebase_config = load_firebase_config()
auth_user = st.session_state.auth_user or {}
auth_name = auth_user.get("display_name", "").strip() if auth_user else ""
auth_email = auth_user.get("email", "").strip() if auth_user else ""
auth_label = auth_name or auth_email or "Guest"
auth_badge_html = (
    '<span style="display:inline-flex;align-items:center;gap:6px;padding:5px 13px;'
    'border-radius:99px;background:rgba(255,255,255,0.08);'
    'border:1px solid rgba(255,255,255,0.12);font-size:11px;font-weight:600;'
    'color:#f9fafb;max-width:220px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">'
    + ('<span style="width:7px;height:7px;border-radius:50%;background:#60a5fa;'
       'box-shadow:0 0 8px rgba(96,165,250,0.8);"></span>' if auth_email else
       '<span style="width:7px;height:7px;border-radius:50%;background:#9ca3af;"></span>')
    + f'{auth_label}'
    + '</span>'
)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TOPBAR — clean, no f-string nesting issues
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
_mpill_html = ""
if music_playing:
    _mpill_html = (
        '<span style="display:inline-flex;align-items:center;gap:5px;padding:4px 12px;'
        'border-radius:99px;background:rgba(109,40,217,0.15);'
        'border:1px solid rgba(109,40,217,0.3);font-size:11px;color:#c4b5fd;font-weight:600;">'
        + f'\u266a {song_name[:18]}...'
        + '</span>'
    )

_tb_html = (
    '<div style="display:flex;align-items:center;justify-content:space-between;'
    'padding:12px 24px;'
    'background:linear-gradient(135deg,#1a0533 0%,#0f172a 60%,#052e16 100%);'
    'border-bottom:1px solid rgba(255,255,255,0.06);margin:0;">'

    # Left: logo + name
    '<div style="display:flex;align-items:center;gap:12px;">'
    '<div style="position:relative;width:38px;height:38px;flex-shrink:0;">'
    '<div style="width:38px;height:38px;border-radius:10px;'
    'background:linear-gradient(135deg,#7c3aed,#2563eb,#059669);'
    'display:flex;align-items:center;justify-content:center;'
    'box-shadow:0 4px 15px rgba(124,58,237,0.4);">'
    # mic SVG icon
    '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<rect x="9" y="2" width="6" height="12" rx="3" fill="white" opacity="0.9"/>'
    '<path d="M5 11a7 7 0 0 0 14 0" stroke="white" stroke-width="2" stroke-linecap="round"/>'
    '<line x1="12" y1="18" x2="12" y2="22" stroke="white" stroke-width="2" stroke-linecap="round"/>'
    '<line x1="9" y1="22" x2="15" y2="22" stroke="white" stroke-width="2" stroke-linecap="round"/>'
    '</svg>'
    '</div>'
    # green online dot
    '<div style="position:absolute;bottom:-2px;right:-2px;width:11px;height:11px;'
    'border-radius:50%;background:#10b981;border:2px solid #0f172a;"></div>'
    '</div>'
    # ALM name
    '<div>'
    '<div style="display:flex;align-items:center;gap:8px;">'
    '<span style="font-size:20px;font-weight:800;letter-spacing:-0.5px;'
    'background:linear-gradient(90deg,#a78bfa,#60a5fa,#34d399);'
    '-webkit-background-clip:text;-webkit-text-fill-color:transparent;">ALM</span>'
    '<span style="font-size:9px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;'
    'color:rgba(255,255,255,0.4);padding:2px 7px;border-radius:4px;'
    'background:rgba(255,255,255,0.08);border:1px solid rgba(255,255,255,0.12);">BETA</span>'
    '</div>'
    '<div style="font-size:10px;color:rgba(255,255,255,0.4);margin-top:2px;">'
    'Audio Language Model &nbsp;&middot;&nbsp; 10 Languages'
    '</div>'
    '</div>'
    '</div>'

    # Right: music pill + auth + online
    '<div style="display:flex;align-items:center;gap:8px;">'
    + _mpill_html +
    auth_badge_html +
    '<span style="display:inline-flex;align-items:center;gap:6px;padding:5px 13px;'
    'border-radius:99px;background:rgba(16,185,129,0.12);'
    'border:1px solid rgba(16,185,129,0.25);font-size:11px;font-weight:600;color:#34d399;">'
    '<span style="width:7px;height:7px;border-radius:50%;background:#10b981;'
    'box-shadow:0 0 8px #10b981;"></span>Online'
    '</span>'
    '</div>'
    '</div>'
)
st.markdown(_tb_html, unsafe_allow_html=True)

if st.session_state.pending_voice_audio:
    st.audio(
        st.session_state.pending_voice_audio,
        format=st.session_state.pending_voice_mime or "audio/mpeg",
        autoplay=True,
    )
    st.session_state.pending_voice_audio = None

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 3 COLUMNS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
col_sb, col_main, col_sm = st.columns(
    [0.82, 2.95, 1.02] if sm_open else [0.82, 3.92, 0.06])

# Force ALL backgrounds to beige — kills ALL black boxes
#

# ════════════════════════════════════════════════════════
# SIDEBAR
# ════════════════════════════════════════════════════════
with col_sb:
    spk_status = "ON" if st.session_state.autospeak else "OFF"
    spk_col    = "#10b981" if st.session_state.autospeak else "#ef4444"

    # Section header - DARK VERSION
    st.markdown(
        '<div style="background:#1a1a1c; border-bottom:1px solid rgba(255,255,255,0.05);'
        'padding:8px 6px 4px; font-family:Inter,sans-serif;">'
        '<div style="font-size:8px; font-weight:700; letter-spacing:.1em;'
        'text-transform:uppercase; color:#6b7280; padding:2px 4px 6px;">ASSISTANT</div>'
        '</div>',
        unsafe_allow_html=True)

    auth_component_state = render_firebase_auth(
        firebase_config,
        st.session_state.auth_user,
        st.session_state.auth_error,
    )
    auth_event = (auth_component_state or {}).get("auth_event") or {}
    auth_event_id = auth_event.get("event_id", "")
    if auth_event_id and auth_event_id != st.session_state.last_auth_event_id:
        st.session_state.last_auth_event_id = auth_event_id
        action = auth_event.get("action")
        if action == "login":
            st.session_state.auth_user = auth_event.get("user") or {}
            st.session_state.auth_error = ""
            st.rerun()
        if action == "logout":
            st.session_state.auth_user = None
            st.session_state.auth_error = ""
            st.rerun()
        if action == "error":
            st.session_state.auth_error = auth_event.get("error") or "Google sign-in failed."
            st.rerun()

    if st.session_state.auth_user and st.session_state.auth_user.get("email"):
        st.markdown(
            textwrap.dedent(f"""
            <div style="padding:7px 2px 0;color:#9ca3af;font-size:10px;line-height:1.5;">
              Signed in as <span style="color:#e9d5ff;font-weight:600;">{st.session_state.auth_user.get("email")}</span>
            </div>
            """),
            unsafe_allow_html=True,
        )

    # Navigation buttons
    nav_pages = [
        ("💬   Conversation", "chat"),
        ("🎵   Music",        "music"),
        ("📋   History",      "history"),
        ("⚙️   Settings",     "settings"),
    ]
    for lbl, pg in nav_pages:
        is_active = (st.session_state.page == pg)
        btn_type = "primary" if is_active else "secondary"
        if st.button(lbl, key=f"nav_{pg}", use_container_width=True, type=btn_type):
            st.session_state.page = pg
            st.rerun()

    # Languages + powered by - DARK VERSION
    st.markdown(
        '<div style="background:#111113; padding:4px 6px; font-family:Inter,sans-serif; margin-top:4px;">'
        '<div style="font-size:8px; font-weight:700; letter-spacing:.1em;'
        'text-transform:uppercase; color:#6b7280; padding:8px 4px 4px;">LANGUAGES</div>'
        # The Language Box Fix
        '<div style="padding:6px 10px; border-radius:8px; background:rgba(109,40,217,0.2);'
        'color:#a78bfa; border:1px solid rgba(109,40,217,0.3); font-size:11.5px; font-weight:600; margin-bottom:8px;">'
        '🌐 Auto-detect</div>'
        '<div style="color:#9ca3af; font-size:10.5px; line-height:1.8; padding:0 4px;">'
        '🇮🇳 Hindi &nbsp;·&nbsp; Marathi &nbsp;·&nbsp; Gujarati<br>'
        '🇮🇳 Tamil &nbsp;·&nbsp; Telugu &nbsp;·&nbsp; Kannada<br>'
        '🇮🇳 Malayalam &nbsp;·&nbsp; Bengali &nbsp;·&nbsp; Punjabi</div>'
        '<div style="font-size:8px; font-weight:700; letter-spacing:.1em;'
        'text-transform:uppercase; color:#6b7280; padding:12px 4px 4px;">POWERED BY</div>'
        '<div style="color:#6b7280; font-size:10px; line-height:1.8; padding:0 4px;">'
        f'⚡ Groq Whisper<br>🧠 {LLM_DISPLAY}<br>🎯 YAMNet 521</div>'
        '<div style="border-top:1px solid rgba(255,255,255,0.05); margin-top:10px; padding:8px 4px 2px;">'
        f'<span style="color:#9ca3af; font-size:10.5px;">🔊 Voice &nbsp;</span>'
        f'<span style="font-size:10px; color:{spk_col}; font-weight:700;">{spk_status}</span>'
        '</div></div>',
        unsafe_allow_html=True)

    selected_lang_label = next(
        label for label, code in LANG_OVERRIDE_OPTIONS.items()
        if code == st.session_state.lang_override
    )
    selected_lang_label = st.selectbox(
        "Language",
        list(LANG_OVERRIDE_OPTIONS.keys()),
        index=list(LANG_OVERRIDE_OPTIONS.keys()).index(selected_lang_label),
        key="lang_override_label",
        help="Use Auto-detect normally. For the presentation, choose a language if auto-detect is uncertain.",
    )
    st.session_state.lang_override = LANG_OVERRIDE_OPTIONS[selected_lang_label]



# ════════════════════════════════════════════════════════
# MAIN CONTENT
# ════════════════════════════════════════════════════════
with col_main:

    # ── HISTORY PAGE ──────────────────────────────────
    if page == "history":
        st.markdown('''<div class="chat-col-header">
          <div><div class="chat-col-title">📋 History</div>
          <div class="chat-col-sub">All past conversations</div></div>
        </div>''', unsafe_allow_html=True)
        convs = [m for m in st.session_state.history if m["role"] in ("user","assistant")]
        if not convs:
            st.info("No history yet. Start a conversation!")
        else:
            hbox = st.container(height=480, border=False)
            with hbox:
                for m in convs:
                    if m["role"] == "user":
                        st.markdown(
                            f'<div class="msg-user-wrap"><div class="msg-user">'
                            f'<div class="msg-label">You</div>{m["content"]}</div></div>',
                            unsafe_allow_html=True)
                    else:
                        st.markdown(
                            f'<div class="msg-alm-wrap"><div class="msg-alm-gem">A</div>'
                            f'<div class="msg-alm"><div class="msg-label">ALM</div>{m["content"]}</div></div>',
                            unsafe_allow_html=True)
        if st.button("🗑 Clear History", key="clr_hist"):
            st.session_state.history = []
            st.rerun()
        send_btn = False; text_q = ""

    # ── MUSIC PAGE ────────────────────────────────────
    elif page == "music":
        st.markdown('''<div class="chat-col-header">
          <div><div class="chat-col-title">🎵 Music Player</div>
          <div class="chat-col-sub">Play any song via YouTube + VLC</div></div>
        </div>''', unsafe_allow_html=True)
        st.write("")
        if music_playing:
            st.markdown(f'''<div class="music-bar">
              <div class="eq"><span></span><span></span><span></span>
                <span></span><span></span></div>
              <div><div class="music-title">{song_name}</div>
                <div class="music-sub">NOW PLAYING · VLC ENGINE</div></div>
            </div>''', unsafe_allow_html=True)
            if st.button("⏹ Stop Music", type="primary", key="ms"):
                stop_music(); st.rerun()
        else:
            sq = st.text_input("Song name", placeholder="Tum Hi Ho, Kesariya, Shape of You...",
                               key="sq_inp")
            if st.button("▶  Play Song", key="mp") and sq:
                r = play_song(sq)
                st.session_state.history.append({"role":"action","content":r})
                st.rerun()
        send_btn = False; text_q = ""

    # ── SETTINGS PAGE ─────────────────────────────────
    elif page == "settings":
        st.markdown('''<div class="chat-col-header">
          <div><div class="chat-col-title">⚙️ Settings</div>
          <div class="chat-col-sub">Configure ALM preferences</div></div>
        </div>''', unsafe_allow_html=True)
        st.write("")
        new_spk = st.toggle("🔊 Voice Response (TTS)", value=st.session_state.autospeak)
        st.session_state.autospeak = new_spk
        st.markdown(
            f'''
        <div style="margin-top:12px;padding:14px;background:white;border-radius:12px;
          border:1px solid rgba(0,0,0,0.09);font-size:13px;color:#555;line-height:1.8;">
          <div style="font-weight:600;color:#1c1c1c;margin-bottom:6px;">About ALM</div>
          🎓 Ashish Laxman Navtake · Roll: 20242MCA0038<br>
          📚 MCA — Deep Learning Based Audio Language Model<br>
          🎯 Speech + Non-Speech Understanding Together<br>
          ⚡ Groq Whisper + {LLM_DISPLAY} + YAMNet 521 + Browser/Edge TTS
        </div>''',
            unsafe_allow_html=True,
        )
        st.write("")
        if st.button("🗑 Clear All Chat Data", key="clr_all"):
            st.session_state.history = []
            st.session_state.introduced = False
            st.rerun()
        send_btn = False; text_q = ""

    # ── CHAT PAGE (DEFAULT) ───────────────────────────
    else:
        st.markdown('''<div class="chat-col-header">
          <div>
            <div class="chat-col-title">Conversation</div>
            <div class="chat-col-sub">Auto-stop mic · 10 languages · YAMNet 521</div>
          </div>
          <div class="together-badge">✦ Listen + Think + Understand — Together</div>
        </div>''', unsafe_allow_html=True)

        if not st.session_state.introduced:
            st.session_state.introduced = True
            st.session_state.history.insert(0, {"role":"intro","content":INTRO_MSG})
            if sd is None:
                queue_browser_speech(INTRO_MSG, "en")
            else:
                threading.Thread(target=play_tts, args=(INTRO_MSG,"en"), daemon=True).start()

        chat_box = st.container(height=400, border=False)
        with chat_box:
            for m in st.session_state.history:
                role = m["role"]
                if role == "intro":
                    st.markdown(
                        f'<div class="msg-intro"><div class="msg-label">ALM — Ready</div>{m["content"]}</div>',
                        unsafe_allow_html=True)
                elif role == "user":
                    st.markdown(
                        f'<div class="msg-user-wrap"><div class="msg-user">'
                        f'<div class="msg-label">You</div>{m["content"]}</div></div>',
                        unsafe_allow_html=True)
                elif role == "action":
                    st.markdown(f'<div class="msg-action">\u26a1 {m["content"]}</div>',
                                unsafe_allow_html=True)
                elif role == "analysis":
                    lang_name = m.get("lang_name","English")
                    ctx       = m.get("context","normal").title()
                    speech    = m.get("speech","—")
                    bg        = m.get("events","—")
                    st.markdown(
                        f'<div class="msg-analysis">'
                        f'<div class="analysis-title">◈ Audio Analysis</div>'
                        f'<div class="a-row"><span class="a-key">\U0001f3a4 Speech</span>'
                        f'<span class="a-val">"{speech}"</span></div>'
                        f'<div class="a-row"><span class="a-key">\U0001f50a Background</span>'
                        f'<span class="a-val">{bg}</span></div>'
                        f'<div class="a-row"><span class="a-key">\U0001f310 Language</span>'
                        f'<span class="a-val lang">{lang_name} · {ctx}</span></div>'
                        f'</div>', unsafe_allow_html=True)
                else:
                    txt = m["content"]
                    extra = ""
                    if music_playing and any(k in txt.lower() for k in ["playing","baja","song","music"]):
                        extra = (f'<div class="music-bar">'
                                 f'<div class="eq"><span></span><span></span><span></span>'
                                 f'<span></span><span></span></div>'
                                 f'<div><div class="music-title">{song_name}</div>'
                                 f'<div class="music-sub">NOW PLAYING</div></div></div>')
                    st.markdown(
                        f'<div class="msg-alm-wrap"><div class="msg-alm-gem">A</div>'
                        f'<div class="msg-alm"><div class="msg-label">ALM</div>{txt}</div></div>{extra}',
                        unsafe_allow_html=True)

        text_q = st.text_area("Input", height=58,
            placeholder="Speak or type in any language (Hindi, Marathi, English...)",
            label_visibility="collapsed", key="textq")

        if sd is None:
            browser_audio_state = render_browser_audio_recorder(
                enabled=True,
                error_message=st.session_state.get("browser_audio_error", ""),
                recording=st.session_state.get("browser_audio_recording", False),
                key="browser_audio_recorder",
            )
            browser_event = (browser_audio_state or {}).get("audio_event") or {}
            browser_event_id = browser_event.get("event_id", "")
            if browser_event_id and browser_event_id != st.session_state.last_browser_audio_sig:
                st.session_state.last_browser_audio_sig = browser_event_id
                if browser_event.get("action") == "recorded":
                    audio_b64 = browser_event.get("audio_base64", "")
                    audio_bytes = base64.b64decode(audio_b64) if audio_b64 else b""
                    st.session_state.audio_data = load_audio_from_bytes(audio_bytes)
                    st.session_state.auto_trigger = True
                    st.success("Audio captured in your browser. Processing now...")
                elif browser_event.get("action") == "error":
                    st.session_state.browser_audio_error = browser_event.get("error") or "Microphone access failed."
                    st.error(st.session_state.browser_audio_error)
        else:
            st.caption("Browser microphone is available in cloud. Local mic uses your PC.")

        r1, r2, r3, r4 = st.columns([1.4, 1, 1, 0.8])
        with r1:
            send_btn = st.button("▶  Process", key="procbtn", use_container_width=True)
        with r2:
            if sd is not None:
                if st.button("🎙  Record", key="recbtn", use_container_width=True):
                    with st.spinner("🎙 Listening... speak now, auto-stops!"):
                        st.session_state.audio_data = record_audio()
                    st.session_state.auto_trigger = True
                    st.rerun()
            else:
                st.button("🎙  Browser Mic", key="recbtn_disabled", use_container_width=True, disabled=True)
        with r3:
            if music_playing:
                if st.button("⏹ Stop", key="stopbtn", use_container_width=True):
                    stop_music(); st.rerun()
            else:
                if st.button("🗑 Clear", key="clrbtn", use_container_width=True):
                    st.session_state.history = []
                    st.session_state.introduced = False
                    st.rerun()
        with r4:
            new_spk = st.toggle("🔊", value=st.session_state.autospeak, key="spk_tog")
            st.session_state.autospeak = new_spk

        if st.session_state.audio_data is not None:
            st.markdown('<p style="font-size:11px;color:#059669;margin:3px 0;">'
                        '\u2713 Audio captured — click Process</p>', unsafe_allow_html=True)
        st.markdown('<div class="input-hint">ALM listens to speech AND background sounds simultaneously</div>',
                    unsafe_allow_html=True)

# ════════════════════════════════════════════════════════
# SOUND MONITOR
# ════════════════════════════════════════════════════════
with col_sm:
    if st.button("◀" if sm_open else "▶", key="sm_tog",
                 help="Toggle Sound Monitor", use_container_width=True):
        st.session_state.sm_open = not sm_open
        st.rerun()


    if not sm_open:
        st.stop()

    latest = next((m for m in reversed(st.session_state.history)
                   if m.get("role") == "analysis"), None)

    ctx      = (latest.get("context","normal") if latest else "normal").lower()
    lang_n   = latest.get("lang_name","—") if latest else "—"
    speech_t = latest.get("speech","—")    if latest else "—"

    yamnet_scored = []
    if latest:
        ys = latest.get("yamnet_scored", [])
        yamnet_scored = [[str(e[0]), int(e[1])] for e in ys
                        if isinstance(e,(list,tuple)) and len(e)==2]

    ENV = {
        "normal":    ("#10b981","#059669","\U0001f7e2 Normal",   "Quiet environment"),
        "cheerful":  ("#f59e0b","#d97706","\U0001f3b5 Cheerful", "Music detected"),
        "noisy":     ("#d97706","#d97706","\U0001f508 Noisy",    "High background noise"),
        "emergency": ("#ef4444","#dc2626","\U0001f6a8 Emergency","Alert sound!"),
        "silent":    ("#10b981","#059669","\U0001f507 Silent",   "Very quiet"),
        "distressed":("#d97706","#d97706","\U0001f630 Distress", "Distress detected"),
    }
    dot_c, lbl_c, env_lbl, env_meta = ENV.get(ctx, ENV["normal"])

    rms_val = {"normal":"Low","cheerful":"Medium","noisy":"High",
               "emergency":"Very High","silent":"Minimal"}.get(ctx,"Low")
    rms_col = "#dc2626" if ctx in ("emergency","noisy") else               "#d97706" if ctx=="cheerful" else "#059669"

    ICONS  = {"speech":"\U0001f3a4","music":"\U0001f3b5","singing":"\U0001f3b5",
              "guitar":"\U0001f3b8","keyboard":"\u2328","typing":"\u2328",
              "indoor":"\U0001f3e0","outdoor":"\U0001f333","siren":"\U0001f6a8",
              "alarm":"\U0001f6a8","emergency":"\U0001f6a8","silence":"\U0001f507",
              "noise":"\U0001f508","crowd":"\U0001f465","wind":"\U0001f4a8",
              "rain":"\U0001f327","water":"\U0001f4a7","dog":"\U0001f415",
              "bird":"\U0001f426","cat":"\U0001f431","vehicle":"\U0001f697"}
    COLORS = {"speech":"#7c3aed","music":"#059669","singing":"#059669",
              "guitar":"#059669","keyboard":"#2563eb","typing":"#2563eb",
              "indoor":"#d97706","siren":"#dc2626","alarm":"#dc2626",
              "emergency":"#dc2626","silence":"#9ca3af","noise":"#f59e0b"}

    def mk_bar(name, pct):
        nl    = name.lower()
        icon  = next((v for k,v in ICONS.items()  if k in nl), "\U0001f3a7")
        color = next((v for k,v in COLORS.items() if k in nl), "#6b7280")
        bar_html = (
            '<div style="margin-bottom:7px">'
            '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:3px">'
            f'<span style="font-size:11.5px;color:#444;font-weight:500;">{icon} {name[:20]}</span>'
            f'<span style="font-size:10.5px;font-weight:700;color:{color};font-family:monospace;">{pct}%</span>'
            '</div>'
            '<div style="height:5px;border-radius:99px;background:rgba(0,0,0,0.08);overflow:hidden;">'
            f'<div style="width:{pct}%;height:100%;border-radius:99px;background:{color};"></div>'
            '</div></div>'
        )
        return bar_html

    if yamnet_scored:
        bars = "".join(mk_bar(n, p) for n, p in yamnet_scored[:5])
    elif ctx == "emergency":
        bars = mk_bar("Siren/Alarm",91) + mk_bar("Speech",72) + mk_bar("Indoor env",38)
    elif ctx == "cheerful":
        bars = mk_bar("Speech",85) + mk_bar("Music",74) + mk_bar("Indoor env",28)
    elif ctx == "noisy":
        bars = mk_bar("Speech",68) + mk_bar("Noise",60) + mk_bar("Indoor env",44)
    else:
        bars = mk_bar("Speech",80) + mk_bar("Indoor env",32) + mk_bar("Silence",8)

    em_alert = ""
    if ctx == "emergency":
        em_alert = (
            '<div style="background:rgba(254,242,242,0.95);'
            'border:1px solid rgba(220,38,38,0.28);'
            'border-left:3px solid #dc2626;border-radius:0 9px 9px 0;padding:9px 11px;">'
            '<div style="font-size:12.5px;font-weight:700;color:#dc2626;">\U0001f6a8 Emergency Detected!</div>'
            '<div style="font-size:10.5px;color:#991b1b;margin-top:2px;">Siren/Alarm — Stay alert!</div>'
            '</div>'
        )

    sd = speech_t[:34] + "..." if len(speech_t) > 34 else speech_t

    sm_html = (
        '<!DOCTYPE html><html style="background:#f5f2ec"><head><meta charset="UTF-8"><style>'
        '*{box-sizing:border-box;margin:0;padding:0;}'
        'body{font-family:Segoe UI,Inter,sans-serif;background:#f5f2ec;color:#1c1c1c;font-size:12px;}'
        '.hdr{display:flex;align-items:center;justify-content:space-between;'
        'padding:8px 11px;border-bottom:1px solid rgba(0,0,0,0.09);background:#f5f2ec;position:sticky;top:0;}'
        '.htit{font-size:12.5px;font-weight:600;display:flex;align-items:center;gap:5px;}'
        '.live{font-size:8px;font-weight:700;letter-spacing:.07em;padding:2px 6px;border-radius:99px;'
        'background:rgba(220,38,38,0.1);border:1px solid rgba(220,38,38,0.18);'
        'color:#dc2626;text-transform:uppercase;animation:lv 1.5s ease-in-out infinite;}'
        '@keyframes lv{0%,100%{opacity:1}50%{opacity:0.4}}'
        '.body{padding:9px 10px;display:flex;flex-direction:column;gap:8px;}'
        '.proof{background:rgba(109,40,217,0.05);border:1px solid rgba(109,40,217,0.13);'
        'border-radius:9px;padding:7px 10px;font-size:11px;color:#6d28d9;'
        'font-weight:600;text-align:center;line-height:1.5;}'
        '.proof small{display:block;font-size:9px;color:#888;font-weight:400;margin-top:2px;}'
        '.card{background:#fff;border:1px solid rgba(0,0,0,0.09);border-radius:9px;'
        'padding:8px 10px;box-shadow:0 1px 4px rgba(0,0,0,0.05);}'
        '.ct{font-size:8px;font-weight:700;letter-spacing:.09em;text-transform:uppercase;color:#888;margin-bottom:6px;}'
        '.sbox{background:rgba(109,40,217,0.04);border:1px solid rgba(109,40,217,0.11);'
        'border-radius:7px;padding:6px 9px;font-size:12px;color:#444;margin-top:4px;}'
        '.slbl{font-size:7.5px;color:#6d28d9;font-weight:700;letter-spacing:.08em;'
        'text-transform:uppercase;margin-bottom:3px;}'
        '.er{display:flex;align-items:center;gap:6px;}'
        '.dt{width:9px;height:9px;border-radius:50%;flex-shrink:0;}'
        '.el{font-weight:600;font-size:13px;}'
        '.em{font-size:9px;color:#888;margin-top:3px;}'
        '.sr{display:flex;justify-content:space-between;padding:4px 0;'
        'border-bottom:1px solid rgba(0,0,0,0.06);font-size:11px;}'
        '.sr:last-child{border-bottom:none;}'
        '.sk{color:#888;}.sv{font-weight:600;font-family:monospace;}'
        '</style></head><body>'
        '<div class="hdr"><div class="htit">\U0001f50a Sound Monitor'
        '<span class="live">LIVE</span></div></div>'
        '<div class="body">'
        '<div class="proof">\u2726 Speech + Non-Speech Together'
        '<small>"Listen \u00b7 Think \u00b7 Understand \u2014 Together"</small></div>'
        + em_alert +
        '<div class="card"><div class="ct">Latest Speech</div>'
        '<div class="sbox"><div class="slbl">\U0001f3a4 Detected</div>'
        + sd +
        '</div></div>'
        '<div class="card"><div class="ct">Environment</div>'
        '<div class="er">'
        f'<div class="dt" style="background:{dot_c};box-shadow:0 0 7px {dot_c};"></div>'
        f'<div class="el" style="color:{lbl_c};">{env_lbl}</div>'
        '</div>'
        f'<div class="em">{env_meta}</div>'
        '</div>'
        '<div class="card"><div class="ct">Detected Sounds \u00b7 YAMNet 521</div>'
        + bars +
        '</div>'
        '<div class="card"><div class="ct">Acoustic Stats</div>'
        f'<div class="sr"><div class="sk">Language</div><div class="sv" style="color:#6d28d9;">{lang_n}</div></div>'
        f'<div class="sr"><div class="sk">RMS Energy</div><div class="sv" style="color:{rms_col};">{rms_val}</div></div>'
        '<div class="sr"><div class="sk">Sample Rate</div><div class="sv">16,000 Hz</div></div>'
        '<div class="sr"><div class="sk">ASR</div><div class="sv" style="color:#6d28d9;">Whisper \u26a1</div></div>'
        f'<div class="sr"><div class="sk">LLM</div><div class="sv" style="color:#6d28d9;">{LLM_DISPLAY}</div></div>'
        f'<div class="sr"><div class="sk">TTS</div><div class="sv">{"Browser speech" if sd is None else "Edge Neural"}</div></div>'
        '</div></div></body></html>'
    )
    stc.html(sm_html, height=660, scrolling=True)

# ════════════════════════════════════════════════════════
# PROCESS PIPELINE
# ════════════════════════════════════════════════════════
if page != "chat":
    st.stop()

auto_speak     = st.session_state.autospeak
should_process = send_btn or st.session_state.auto_trigger
if st.session_state.auto_trigger:
    st.session_state.auto_trigger = False

if should_process:
    audio_data = st.session_state.audio_data
    st.session_state.audio_data = None
    if audio_data is None and not text_q.strip():
        st.warning("\u26a0\ufe0f No input — click Mic or type something!"); st.stop()

    with st.spinner("\U0001f9e0 ALM is thinking..."):
        transcript, reply, analysis, action, lang = run_pipeline(
            audio_data,
            text_q,
            st.session_state.lang_override,
        )

    if not transcript:
        st.warning("Could not detect speech. Speak clearly or type!"); st.stop()

    if analysis:
        analysis["lang_name"] = LANG_NAMES.get(lang, "English \U0001f310")
        st.session_state.history.append({"role":"analysis", **analysis})
    st.session_state.history.append({"role":"user",      "content": transcript})
    if action:
        st.session_state.history.append({"role":"action", "content": action})
    st.session_state.history.append({"role":"assistant", "content": reply})

    if auto_speak and reply:
        try:
            if sd is None:
                queue_browser_speech(reply, lang)
            else:
                # Start TTS as background daemon — don't block UI
                threading.Thread(target=play_tts, args=(reply, lang), daemon=True).start()
        except Exception as e:
            print(f"[TTS] {e}")

    st.rerun()  # Show text immediately, TTS plays in background
