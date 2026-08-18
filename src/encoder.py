"""
encoder.py - The Ears of the ALM System
"""
import os, io, csv, subprocess, tempfile
import numpy as np
import librosa
import soundfile as sf
from dotenv import load_dotenv

try:
    import torch
except Exception as e:
    torch = None
    print(f"[Encoder] Torch unavailable, mel embeddings will use NumPy fallback: {e}")

load_dotenv()
SAMPLE_RATE  = int(os.getenv("SAMPLE_RATE", 16000))
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

try:
    import tensorflow as tf
    import tensorflow_hub as hub
except Exception as e:
    tf = None
    hub = None
    print(f"[Encoder] TensorFlow/YAMNet unavailable, acoustic fallback enabled: {e}")
from groq import Groq

# ── Clear corrupted YAMNet cache and reload cleanly ──────
def _load_yamnet():
    import shutil, tempfile
    if hub is None:
        print("[Encoder] TF Hub unavailable, skipping YAMNet load")
        return None
    YAMNET_URL = "https://tfhub.dev/google/yamnet/1"
    # Delete any corrupted cached version
    cache_dir = os.path.join(tempfile.gettempdir(), "tfhub_modules")
    if os.path.isdir(cache_dir):
        for folder in os.listdir(cache_dir):
            folder_path = os.path.join(cache_dir, folder)
            has_pb  = os.path.isfile(os.path.join(folder_path, "saved_model.pb"))
            has_pbt = os.path.isfile(os.path.join(folder_path, "saved_model.pbtxt"))
            if not has_pb and not has_pbt:
                print(f"[Encoder] Removing corrupted cache: {folder_path}")
                shutil.rmtree(folder_path, ignore_errors=True)
    # Set env so TF Hub uses a clean writable cache
    os.environ.setdefault("TFHUB_CACHE_DIR", cache_dir)
    print("[Encoder] Loading YAMNet from TF Hub...")
    try:
        model = hub.load(YAMNET_URL)
        print("[Encoder] YAMNet ready")
        return model
    except Exception as e:
        print(f"[Encoder] YAMNet unavailable, using rule-based fallback: {e}")
        return None

_yamnet = _load_yamnet()

_groq = Groq(api_key=GROQ_API_KEY)
print("[Encoder] Groq Whisper ready")

# ── FULL 521 YAMNet class names ───────────────────────────────────────────────
YAMNET_CLASSES = [
"Speech","Male speech, man speaking","Female speech, woman speaking","Child speech, kid speaking",
"Conversation","Narration, monologue","Babbling","Speech synthesizer","Shout","Bellow","Whoop","Yell",
"Children shouting","Screaming","Whispering","Laughter","Baby laughter","Giggle","Snicker",
"Belly laugh","Chuckle, chortle","Crying, sobbing","Baby cry, infant cry","Whimper","Wail, moan",
"Snoring","Breathing","Wheeze","Sniff","Cough","Throat clearing","Sneeze","Snort","Burp, eructation",
"Hiccup","Fart","Shatter","Biting","Chewing, mastication","Gargling","Stomach rumble",
"Gull, seagull","Crow","Raven","Chicken, rooster","Turkey","Duck","Canada goose","Goose",
"Owl","Pigeon, dove","Canary","Finch","Robin","Sparrow","Gull","Coo","Quack","Gobble","Honk",
"Chirp, tweet","Bird vocalization, bird call, bird song","Frog","Insect","Cricket","Mosquito",
"Bee, wasp, etc.","Cat","Purring","Meow","Hiss","Caterwaul","Dog","Bark","Yip","Growling",
"Whimper (dog)","Howl","Bow-wow","Growl","Bark","Horse","Clip-clop","Neigh, whinny","Cattle, bovine",
"Pig","Goat","Sheep","Elephant","Monkey","Lion","Tiger","Bear","Fox","Deer","Mouse","Squirrel",
"Bird","Wild animals","Domestic animals, pets","Music","Musical instrument","Plucked string instrument",
"Guitar","Electric guitar","Bass guitar","Acoustic guitar","Steel guitar, slide guitar","Tapping (guitar technique)",
"Strum","Banjo","Sitar","Mandolin","Zither","Ukulele","Keyboard (musical)","Piano","Electric piano",
"Organ","Electronic organ","Hammond organ","Synthesizer","Sampler","Harpsichord","Percussion",
"Drum kit","Drum machine","Drum","Snare drum","Rimshot","Drum roll","Bass drum","Timpani",
"Tabla","Cymbal","Hi-hat","Wood block","Tambourine","Rattle","Maraca","Gong","Tubular bells",
"Mallet percussion","Marimba, xylophone","Glockenspiel","Vibraphone","Steelpan","Orchestra","Brass instrument",
"French horn","Trumpet","Trombone","Bowed string instrument","String section","Violin, fiddle","Cello",
"Double bass","Wind instrument, woodwind instrument","Flute","Saxophone","Clarinet","Harp","Bell",
"Church bell","Jingle bell","Bicycle bell","Tuning fork","Chime","Wind chime","Change ringing (campanology)",
"Harmonica","Accordion","Bagpipes","Didgeridoo","Shofar","Theremin","Singing bowl","Scratching (performance technique)",
"Pop music","Hip hop music","Beatboxing","Rock music","Heavy metal","Punk rock","Grunge","Progressive rock",
"Rock and roll","Psychedelic rock","Rhythm and blues","Soul music","Reggae","Country","Swing music",
"Bluegrass","Funk","Folk music","Middle Eastern music","Jazz","Disco","Classical music","Opera",
"Electronic music","House music","Techno","Dubstep","Drum and bass","Electronica","Electronic dance music",
"Ambient music","Trance music","Music of Latin America","Salsa music","Flamenco","Blues","Music for children",
"New-age music","Vocal music","A capella","Music of Africa","Afrobeat","Christian music","Gospel music",
"Music of Asia","Carnatic music","Music of Bollywood","Ska","Traditional music","Independent music",
"Song","Background music","Theme music","Jingle (music)","Soundtrack music","Lullaby","Video game music",
"Christmas music","Dance music","Wedding music","Happy music","Sad music","Tender music","Exciting music",
"Angry music","Scary music","Wind","Rustling leaves","Wind noise (microphone)","Thunderstorm","Thunder",
"Water","Rain","Raindrop","Rain on surface","Stream","Waterfall","Ocean","Waves, surf","Steam","Gurgling",
"Fire","Crackling fire","Stove","Cooking","Frying (food)","Boiling","Microwave oven","Blender",
"Electric shaver, electric razor","Lawn mower","Power tool","Drill","Chainsaw","Hand saw",
"Hammer","Staple gun","Nail gun","Jackhammer","Sawing","Filing (rasp)","Sanding","Power windows, electric windows",
"Typewriter","Computer keyboard","Writing","Fingersnapping","Scissors","Electronic equipment","Printer",
"Camera","Single-lens reflex camera","Mechanisms","Ratchet, pawl","Clock","Tick","Tick-tock","Gears",
"Pulleys","Sewing machine","Mechanical fan","Air conditioning","Cash register","Gasoline engine",
"Engine starting","Idling","Accelerating, revving, vroom","Car","Car passing by","Race car, auto racing",
"Truck","Air brake","Air horn, truck horn","Reversing beeps","Ice cream truck","Bus","Emergency vehicle",
"Police car (siren)","Ambulance (siren)","Fire engine, fire truck (siren)","Civil defense siren",
"Screaming","Bicycle","Skateboard","Train","Train whistle","Train horn","Railroad car, train wagon",
"Train wheels squealing","Subway, metro, underground","Aircraft","Aircraft engine","Jet engine",
"Propeller, airscrew","Helicopter","Fixed-wing aircraft, airplane","Boat, Water vehicle","Sailboat, sailing ship",
"Rowboat, canoe, kayak","Motorboat, speedboat","Ship","Vehicle","Outside, urban or manmade",
"Outside, rural or natural","Inside, small room","Inside, large room or hall","Inside, public space",
"Business district","Quiet room","Concert hall","Ambience, ambient sound","Music","Noise","Sound",
"Cacophony","Silence","Sine wave","Harmonic","Chirp tone","Sound effect","Pulse","Inside, small room",
"Reverberation","Echo","Noise","Environmental noise","Static","Mains hum","Distortion","Sidetone",
"Cacophony","White noise","Pink noise","Throbbing","Vibration","Television","Radio","Radio receiver",
"Telephone","Mobile phone","Ringtone","Telephone bell ringing","Jingle","Dial tone","Busy signal",
"Alarm","Smoke detector, smoke alarm","Car alarm","Siren","Beeping",
"Screaming","Bicycle","Skateboard","Train","Train whistle","Train horn",
"Railroad car, train wagon","Train wheels squealing","Subway, metro, underground",
"Aircraft","Aircraft engine","Jet engine","Propeller, airscrew","Helicopter",
"Fixed-wing aircraft, airplane","Boat, Water vehicle","Sailboat, sailing ship",
"Rowboat, canoe, kayak","Motorboat, speedboat","Ship","Vehicle",
"Outside, urban or manmade","Outside, rural or natural","Inside, small room",
"Inside, large room or hall","Inside, public space","Business district",
"Quiet room","Concert hall","Ambience, ambient sound","Music","Noise","Sound",
"Cacophony","Silence","Sine wave","Harmonic","Chirp tone","Sound effect",
"Pulse","Reverberation","Echo","Static noise","Mains hum","Distortion",
"White noise","Pink noise","Throbbing","Vibration","Television","Radio",
"Radio receiver","Telephone","Mobile phone","Ringtone","Telephone bell ringing",
"Jingle (music)","Dial tone","Busy signal","Alarm clock","Smoke alarm",
"Vehicle alarm","Siren (emergency)","Alert beep","Chime alert",
"Notification sound","Message tone","Doorbell chime","Intercom",
"Mechanical alarm","Digital alarm","Warning tone","Error sound",
"Power down","Startup sound","Connecting sound","Disconnecting sound",
"Camera shutter","Flash","Screenshot","Keyboard click","Touchscreen tap",
"Swipe sound","Scroll sound","Button press","Switch click","Dial click",
"Knob turn","Slider move","Zipper","Velcro","Tape","Staple","Punch",
"Stamp","Emboss","Laminate","Shred","Fold","Crumple","Tear paper",
"Rip fabric","Cut cloth","Sew","Knit","Weave","Spin","Wind thread",
"Brush stroke","Pencil scratch","Chalk on board","Marker squeak",
"Eraser rub","Paper rustle","Book flip","Page turn","Stamp ink","Pour liquid",
"Stir drink","Clink glasses","Chop vegetable","Grate cheese","Crack egg",
"Whisk","Knead dough","Roll pastry","Bake","Cool down","Serve food",
"Eat noisily","Drink noisily","Slurp","Crunch","Chew loudly","Swallow",
"Burp (food)","Sip","Gulp","Nom nom"
]

def _load_yamnet_classes(fallback_classes):
    """
    Prefer the official class map bundled with the TF Hub model. The local
    fallback is kept only so the app can still run if TF Hub does not expose it.
    """
    if _yamnet is None or tf is None:
        print(f"[Encoder] Using fallback YAMNet class map ({len(fallback_classes)} labels)")
        return fallback_classes
    try:
        class_map_path = _yamnet.class_map_path().numpy().decode("utf-8")
        with tf.io.gfile.GFile(class_map_path) as f:
            reader = csv.DictReader(f)
            classes = [row["display_name"] for row in reader]
        if classes:
            print(f"[Encoder] Loaded official YAMNet class map ({len(classes)} labels)")
            return classes
    except Exception as e:
        print(f"[Encoder] Official YAMNet class map unavailable: {e}")
    print(f"[Encoder] Using fallback YAMNet class map ({len(fallback_classes)} labels)")
    return fallback_classes

YAMNET_CLASSES = _load_yamnet_classes(YAMNET_CLASSES)

def _get_yamnet_name(idx: int) -> str:
    if idx < len(YAMNET_CLASSES):
        return YAMNET_CLASSES[idx]
    return f"Sound_{idx}"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# AUDIO LOADERS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def load_audio_from_file(path):
    audio, _ = librosa.load(path, sr=SAMPLE_RATE, mono=True)
    return audio

def load_audio_from_bytes(audio_bytes):
    try:
        audio, sr = sf.read(io.BytesIO(audio_bytes))
        if audio.ndim > 1:
            audio = audio.mean(axis=1)
        if sr != SAMPLE_RATE:
            audio = librosa.resample(audio, orig_sr=sr, target_sr=SAMPLE_RATE)
        return audio.astype(np.float32)
    except Exception:
        # Browser recorders often return WebM/Opus. Convert through ffmpeg if available.
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".webm") as src_tmp:
                src_tmp.write(audio_bytes)
                src_path = src_tmp.name
            dst_path = src_path + ".wav"
            try:
                subprocess.run(
                    ["ffmpeg", "-y", "-i", src_path, "-ac", "1", "-ar", str(SAMPLE_RATE), dst_path],
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                audio, sr = sf.read(dst_path)
                if audio.ndim > 1:
                    audio = audio.mean(axis=1)
                if sr != SAMPLE_RATE:
                    audio = librosa.resample(audio, orig_sr=sr, target_sr=SAMPLE_RATE)
                return audio.astype(np.float32)
            finally:
                for p in (src_path, dst_path):
                    try:
                        if p and os.path.exists(p):
                            os.unlink(p)
                    except Exception:
                        pass
        except Exception:
            audio, sr = librosa.load(io.BytesIO(audio_bytes), sr=SAMPLE_RATE, mono=True)
            return audio.astype(np.float32)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# RULE-BASED DETECTION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def detect_non_speech_events(audio, sr=SAMPLE_RATE):
    events  = []
    context = "normal"
    rms      = float(np.sqrt(np.mean(audio**2)))
    zcr      = float(np.mean(librosa.feature.zero_crossing_rate(audio)))
    centroid = float(np.mean(librosa.feature.spectral_centroid(y=audio, sr=sr)))

    if rms > 0.10 and zcr > 0.12:   events.append("alarm_or_siren"); context = "emergency"
    if rms < 0.01:                   events.append("silence");        context = "silent"
    if zcr < 0.05 and centroid < 1500 and rms > 0.02: events.append("crying"); context = "distressed"
    if centroid > 4000 and zcr > 0.1: events.append("laughter");     context = "cheerful"
    if rms > 0.04 and zcr > 0.07 and centroid > 2000 and context == "normal":
        events.append("noisy_env"); context = "noisy"

    return {
        "events":   events if events else ["speech_only"],
        "context":  context,
        "rms":      round(rms, 4),
        "zcr":      round(zcr, 4),
        "centroid": round(centroid, 1),
    }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# YAMNET — lower threshold so it picks up more sounds
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def detect_yamnet_events(audio, sr=SAMPLE_RATE, top_k=4, threshold=0.50):
    """
    Returns list of (name, pct) tuples.
    STRICT threshold=0.50 — only report sounds genuinely detected.
    Speech classes skipped (Whisper handles that) — we focus on BACKGROUND.
    Emergency classes (siren/alarm) use lower threshold=0.08 so they are never missed.
    """
    # ── NOISE GATE: skip YAMNet entirely if room is near-silent ─────────────
    import numpy as _np
    _rms = float(_np.sqrt(_np.mean(audio.astype(_np.float32) ** 2)))
    if _yamnet is None:
        print("[YAMNet] Model unavailable - returning rule-based speech fallback")
        return [("Speech", 75)]
    if _rms < 0.004:
        print(f"[YAMNet] Noise gate (rms={_rms:.4f}) - returning Speech only")
        return [("Speech", 75)]

    # All pure-speech class indices to skip
    SPEECH_CLASSES = {0,1,2,3,4,5,6,7,8,9,10,11,12,13}

    emergency_keywords = (
        "siren", "alarm", "smoke detector", "ambulance", "police",
        "fire engine", "emergency vehicle", "civil defense", "beeping",
    )

    if sr != 16000:
        audio = librosa.resample(audio, orig_sr=sr, target_sr=16000)

    scores, _, _ = _yamnet(audio)
    mean_scores  = tf.reduce_mean(scores, axis=0).numpy()
    all_indices  = mean_scores.argsort()[::-1]

    # Speech score for display
    speech_pct = min(99, max(50, int(float(mean_scores[0]) * 100)))
    results    = [("Speech", speech_pct)]
    seen       = {"Speech"}

    for i in all_indices:
        if len(results) >= top_k:
            break
        idx   = int(i)
        score = float(mean_scores[idx])
        # Skip pure speech
        if idx in SPEECH_CLASSES:
            continue
        name = _get_yamnet_name(idx)
        is_emergency = any(kw in name.lower() for kw in emergency_keywords)
        # Emergency: lower threshold, based on label names instead of brittle indices.
        thr = 0.08 if is_emergency else threshold
        if score < thr:
            continue  # don't break — emergency might appear lower in list
        if name not in seen:
            pct = min(97, int(score * 100))
            results.append((name, pct))
            seen.add(name)

    return results


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MEL EMBEDDING
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def extract_mel_embedding(audio, sr=SAMPLE_RATE):
    mel    = librosa.feature.melspectrogram(y=audio, sr=sr, n_mels=128, fmax=8000)
    mel_db = librosa.power_to_db(mel, ref=np.max)
    mel_db = (mel_db - mel_db.min()) / (mel_db.max() - mel_db.min() + 1e-8)
    if torch is None:
        return mel_db.astype(np.float32)
    return torch.tensor(mel_db, dtype=torch.float32)

def _numpy_to_wav_bytes(audio, sr=SAMPLE_RATE):
    buf = io.BytesIO()
    sf.write(buf, audio, sr, format="WAV")
    buf.seek(0)
    return buf.read()


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MAIN PIPELINE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def transcribe_audio(audio, analysis_audio=None):
    transcript = ""
    language   = "en"
    acoustic_audio = analysis_audio if analysis_audio is not None else audio

    # Step 1: Groq Whisper
    try:
        result     = _groq.audio.transcriptions.create(
            file=("audio.wav", _numpy_to_wav_bytes(audio), "audio/wav"),
            model="whisper-large-v3-turbo",
            response_format="verbose_json",   # ← get language too
        )
        transcript = result.text.strip()
        language   = result.language or "en"
        print(f"[Encoder] Whisper: '{transcript}' | lang={language}")
    except Exception as e:
        print(f"[Encoder] Groq error: {e}")
        try:
            import whisper
            m   = whisper.load_model("tiny")
            res = m.transcribe(audio, fp16=False)
            transcript = res.get("text","").strip()
            language   = res.get("language","en")
        except Exception as e2:
            print(f"[Encoder] Local Whisper failed: {e2}")

    # Step 2: Rule-based
    rule_acoustic = detect_non_speech_events(acoustic_audio)

    # Step 3: YAMNet
    try:
        yamnet_events = detect_yamnet_events(acoustic_audio)
        print(f"[Encoder] YAMNet: {yamnet_events}")
    except Exception as e:
        print(f"[Encoder] YAMNet error: {e}")
        yamnet_events = []

    # Step 4: Safe name extraction from YAMNet (returns list of (name, pct) tuples)
    yamnet_names  = [e[0] if isinstance(e, (tuple,list)) else str(e) for e in yamnet_events]
    yamnet_scored = [[e[0], int(e[1])] for e in yamnet_events if isinstance(e,(tuple,list))]

    # Step 5: Override acoustic context based on YAMNet names
    siren_kw = ["siren","ambulance","police","fire engine","alarm","smoke detector","car alarm","civil defense","emergency vehicle"]
    music_kw = ["music","singing","song","guitar","piano","drum","melody","instrument"]
    if any(kw in y.lower() for y in yamnet_names for kw in siren_kw):
        rule_acoustic["context"] = "emergency"
        if "alarm_or_siren" not in rule_acoustic["events"]:
            rule_acoustic["events"].append("alarm_or_siren")
        print("[Encoder] Siren/alarm detected - EMERGENCY")
    elif any(kw in y.lower() for y in yamnet_names for kw in music_kw) and rule_acoustic["context"] == "normal":
        rule_acoustic["context"] = "cheerful"
        print("[Encoder] Music detected - CHEERFUL")

    return {
        "transcript":    transcript,
        "language":      language,
        "acoustic":      {
            **rule_acoustic,
            "yamnet_events": yamnet_names,
            "yamnet_scored": yamnet_scored,
        },
        "mel_embedding": extract_mel_embedding(acoustic_audio),
    }
