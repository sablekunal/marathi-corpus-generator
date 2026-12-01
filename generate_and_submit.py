from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import os
import random
import threading
import time
import json
import requests


def load_dotenv(path: str = ".env"):
    """Load key=value pairs from a local .env file if present without overriding env vars."""
    if not os.path.exists(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val


load_dotenv()

BASE_URL = os.getenv("TARGET_BASE_URL", "https://marathi-corpus-collection.onrender.com")
FORM_SLUG = os.getenv("FORM_SLUG", "marathi-pilot-2026")
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")
NIM_MODEL = os.getenv("NIM_MODEL", "nvidia/nemotron-3.5-super-vl-120b-a12b")
NIM_URL = "https://integrate.api.nvidia.com/v1/chat/completions"
NUM_SUBMISSIONS = int(os.getenv("NUM_SUBMISSIONS", "150"))
MAX_DURATION_SECONDS = int(os.getenv("MAX_DURATION_SECONDS", "1800"))
MAX_WORKERS = int(os.getenv("MAX_WORKERS", "8"))
MIN_DELAY_SECONDS = float(os.getenv("MIN_DELAY_SECONDS", "15"))
MAX_DELAY_SECONDS = float(os.getenv("MAX_DELAY_SECONDS", "35"))

DISTRICTS = [
    ("पुणे", ["आंबेगाव", "बारामती", "भोर", "दौंड", "हवेली", "इंदापूर", "जुन्नर", "खेड", "मावळ", "मुळशी", "पुरंदर", "शिरूर", "वेल्हे", "पुणे शहर"]),
    ("मुंबई शहर", ["मुंबई शहर"]),
    ("नागपूर", ["भिवापूर", "हिंगणा", "कळमेश्वर", "कामठी", "काटोल", "कुही", "मौदा", "नागपूर (ग्रामिण)", "नागपूर (शहर)", "नरखेड", "पारशिवनी", "रामटेक", "सावनेर", "उमरेड"]),
    ("नाशिक", ["बागलाण", "चांदवड", "देवळा", "दिंडोरी", "इगतपुरी", "कळवण", "मालेगाव", "नांदगाव", "नाशिक", "निफाड", "पेठ", "सिन्नर", "सुरगाणा", "त्र्यंबकेश्वर", "येवला"]),
    ("कोल्हापूर", ["आजरा", "भुदरगड", "चंदगड", "गडहिंग्लज", "गगनबावडा", "हातकणंगले", "कागल", "करवीर", "पन्हाळा", "राधानगरी", "शाहूवाडी", "शिरोळ"]),
    ("सांगली", ["आटपाडी", "जत", "कड़ेगाव", "कवठे महांकाळ", "खानापूर", "मिरज", "पलूस", "शिराळा", "तासगाव", "वाळवा"]),
    ("सातारा", ["खटाव", "कोरेगाव", "खंडाळा", "महाबळेश्वर", "माण", "पाटण", "फलटण", "सातारा", "कराड", "जावळी", "वाई"]),
    ("छत्रपती संभाजीनगर (औरंगाबाद)", ["औरंगाबाद", "कन्नड", "खुलताबाद", "गंगापूर", "पैठण", "फुलंब्री", "वैजापूर", "सिल्लोड", "सोयगाव"]),
    ("बुलढाणा", ["बुलढाणा", "चिखली", "देऊळगाव राजा", "जळगाव जामोद", "खामगाव", "लोणार", "मलकापूर", "मेहकर", "मोताळा", "नांदुरा", "संग्रामपूर", "शेगाव", "सिंदखेड राजा"]),
    ("जळगाव", ["अमळनेर", "भडगाव", "भुसावळ", "बोदवड", "चाळीसगाव", "चोपडा", "धरणगाव", "एरंडोल", "जळगाव", "जामनेर", "मुक्ताईनगर", "पाचोरा", "पारोळा", "रावेर", "यावल"]),
    ("वाशीम", ["कारंजा", "मालेगाव", "मंगरूळपीर", "मानोरा", "रिसोड", "वाशीम"]),
    ("बीड", ["आंबेजोगाई", "आष्टी", "केज", "गेवराई", "धारूर", "पाटोदा", "परळी", "बीड", "माजलगाव", "शिरूर (कासार)", "वडवणी"]),
    ("नांदेड", ["अर्धापूर", "भोकर", "बिलोली", "देगलूर", "धर्माबाद", "हदगाव", "हिमायतनगर", "कंधार", "किनवट", "लोहा", "माहूर", "मुदखेड", "मुखेड", "नांदेड", "नायगाव", "उमरी"]),
    ("अहमदनगर", ["अकोले", "जामखेड", "कर्जत", "कोपरगाव", "नगर", "नेवासा", "पारनेर", "पाथर्डी", "राहाता", "राहुरी", "संगमनेर", "शेवगाव", "श्रीगोंदा", "श्रीरामपूर"]),
    ("अकोला", ["अकोट", "अकोला", "तेल्हारा", "पातूर", "बार्शीटाकळी", "बाळापूर", "मूर्तीजापूर"]),
    ("अमरावती", ["अचलपूर", "अमरावती", "अंजनगाव सुर्जी", "चांदूर बाजार", "चांदूर रेल्वे", "चिखलदरा", "दर्यापूर", "धामणगाव रेल्वे", "धारणी", "नांदगाव खंडेश्वर", "भातकुली", "मोर्शी", "वरुड"]),
    ("चंद्रपूर", ["बल्लारपूर", "भद्रावती", "ब्रह्मपुरी", "चंद्रपूर", "चिमूर", "गोंडपिपरी", "जिवती", "कोरपना", "मूल", "नागभीड", "पोंभुर्णा", "राजुरा", "सावली", "सिंदेवाही", "वरोरा"]),
    ("धुळे", ["धुळे", "साक्री", "शिरपूर", "शिंदखेडा"]),
    ("जालना", ["अंबड", "बदनापूर", "भोकरदन", "घनसावंगी", "जालना", "मंठा", "परतूर", "जाफ्राबाद"]),
    ("लातूर", ["अहमदपूर", "औसा", "चाकूर", "देवणी", "जळकोट", "लातूर", "निलंगा", "रेणापूर", "शिरूर अनंतपाळ", "उदगीर"]),
    ("परभणी", ["गंगाखेड", "जिंतूर", "मानवत", "पाथरी", "परभणी", "पालम", "पूर्णा", "सोनपेठ", "सेलू"]),
    ("रत्नागिरी", ["चिपळूण", "दापोली", "गुहागर", "खेड", "लांजा", "मंडणगड", "राजापूर", "रत्नागिरी", "संगमेश्वर"]),
    ("सोलापूर", ["अक्कलकोट", "बार्शी", "करमाळा", "माढा", "माळशिरस", "मंगळवेढा", "मोहोळ", "पंढरपूर", "सांगोला", "दक्षिण सोलापूर", "उत्तर सोलापूर"]),
    ("ठाणे", ["अंबरनाथ", "भिवंडी", "कल्याण", "मुरबाड", "शहापूर", "ठाणे", "उल्हासनगर"]),
]

DISTRICT_DIALECT_MAP = {
    "पुणे": "देशी / पश्चिम महाराष्ट्र (Deshi / Western Maharashtra)",
    "मुंबई शहर": "कोकणी (Konkani Marathi)",
    "नागपूर": "वऱ्हाडी (Varhadi / Vidarbha)",
    "नाशिक": "देशी / पश्चिम महाराष्ट्र (Deshi / Western Maharashtra)",
    "कोल्हापूर": "कोल्हापुरी / चंदगडी (Kolhapuri / Chandgadi)",
    "सांगली": "देशी / पश्चिम महाराष्ट्र (Deshi / Western Maharashtra)",
    "सातारा": "देशी / पश्चिम महाराष्ट्र (Deshi / Western Maharashtra)",
    "छत्रपती संभाजीनगर (औरंगाबाद)": "मराठवाड्यातील मराठी (Marathwada)",
    "बुलढाणा": "वऱ्हाडी (Varhadi / Vidarbha)",
    "जळगाव": "खानदेशी / अहिराणी (Khandeshi / Ahirani)",
    "वाशीम": "वऱ्हाडी (Varhadi / Vidarbha)",
    "बीड": "मराठवाड्यातील मराठी (Marathwada)",
    "नांदेड": "मराठवाड्यातील मराठी (Marathwada)",
    "अहमदनगर": "देशी / पश्चिम महाराष्ट्र (Deshi / Western Maharashtra)",
    "अकोला": "वऱ्हाडी (Varhadi / Vidarbha)",
    "अमरावती": "वऱ्हाडी (Varhadi / Vidarbha)",
    "चंद्रपूर": "वऱ्हाडी (Varhadi / Vidarbha)",
    "धुळे": "खानदेशी / अहिराणी (Khandeshi / Ahirani)",
    "जालना": "मराठवाड्यातील मराठी (Marathwada)",
    "लातूर": "मराठवाड्यातील मराठी (Marathwada)",
    "परभणी": "मराठवाड्यातील मराठी (Marathwada)",
    "रत्नागिरी": "कोकणी (Konkani Marathi)",
    "सोलापूर": "देशी / पश्चिम महाराष्ट्र (Deshi / Western Maharashtra)",
    "ठाणे": "कोकणी (Konkani Marathi)",
}

AGE_GROUPS = ["18-24", "25-34", "35-44", "45-54", "55+"]
GENDERS = ["पुरुष", "स्त्री", "इतर"]
EDUCATIONS = ["पदवीधर", "पदव्युत्तर", "१२ वी", "१० वी", "पीएचडी"]
RESPONSE_STYLES = [
    "थेट आणि साध्या घरगुती भाषेत स्वतःचा छोटा अनुभव सांगा",
    "मित्रांशी किंवा कुटुंबाशी गप्पा मारताना जसे बोलतो तसे सहज लिहा",
    "तुमच्या गाव-शहरातील दैनंदिन परिस्थितीचे उदाहरण देऊन मत मांडा",
    "थोडक्यात पण मनापासून आणि वास्तववादी शब्दांत उत्तर द्या",
    "पूर्वीचा आणि आताचा फरक सहज बोलण्यातून दाखवत अनुभव सांगा",
]


def fetch_session():
    url = f"{BASE_URL}/api/forms/{FORM_SLUG}/session"
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    return resp.json()


def generate_marathi_answer(
    question_text: str,
    description: str,
    min_words: int,
    max_words: int,
    metadata: dict,
) -> str:
    lower_words = max(min_words, 12)
    upper_words = min(max_words, 65)
    if upper_words <= lower_words:
        upper_words = lower_words + 15

    style_hint = random.choice(RESPONSE_STYLES)
    prompt = f"""तुम्ही महाराष्ट्रातील {metadata["district"]} जिल्ह्यातील {metadata["taluka"]} तालुक्यात राहणारे एक सामान्य मराठी भाषिक व्यक्ती आहात.
तुमची माहिती:
- वयोगट: {metadata["ageGroup"]}
- लिंग: {metadata["gender"]}
- शिक्षण: {metadata["education"]}
- स्थानिक बोली/मराठीचा लहेजा: {metadata["dialect"]}

खालील प्रश्नाचे उत्तर अगदी खऱ्याखुऱ्या, नैसर्गिक आणि दैनंदिन बोलण्यातील मराठीत लिहा, जसे या वयोगटातील आणि या भागातील सामान्य माणूस स्वतःचा अनुभव सांगताना लिहितो.
शैली: {style_hint}.
नियम:
- सुमारे २ ते ४ सहज वाक्यांत (अंदाजे {lower_words} ते {upper_words} शब्द) उत्तर लिहा.
- फक्त देवनागरी मराठीत लिहा.
- पुस्तकी, कृत्रिम किंवा निबंधासारखी भाषा वापरू नका; बुलेट पॉइंट्स, शीर्षक किंवा अवतरण चिन्हे देऊ नका.
- तुमच्या भागातील सहज बोलण्याची लकब व वैयक्तिक अनुभव जाणवला पाहिजे. फक्त थेट उत्तर लिहा.

प्रश्न: {question_text}
सूचना: {description}"""

    headers = {
        "Authorization": f"Bearer {NVIDIA_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": NIM_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.85,
        "max_tokens": 4096,
    }
    for attempt in range(2):
        resp = requests.post(NIM_URL, headers=headers, json=payload, timeout=90)
        resp.raise_for_status()
        choice = resp.json()["choices"][0]
        content = (choice["message"].get("content") or "").strip()
        if content and choice.get("finish_reason") != "length":
            return content
        if attempt == 0:
            time.sleep(1)
    if content:
        return content
    raise RuntimeError(f"Model returned empty content: {json.dumps(choice, ensure_ascii=False)}")


def submit_response(session_id: str, responses_payload: list[dict], metadata: dict):
    submit_url = os.getenv("SUBMIT_URL", f"{BASE_URL}/api/responses/submit")
    payload = {
        "sessionId": session_id,
        "metadata": metadata,
        "responses": responses_payload,
    }
    resp = requests.post(submit_url, json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()


def _answer_question(q: dict, metadata: dict) -> tuple[dict, str, str]:
    q_id = q.get("questionId") or q["id"]
    q_text = q["question"]
    q_desc = q.get("description", "")
    min_w = q.get("minWords", 8)
    max_w = q.get("maxWords", 150)

    ans_text = generate_marathi_answer(q_text, q_desc, min_w, max_w, metadata)
    item = {
        "questionId": q_id,
        "responseText": ans_text,
        "minWords": min_w,
    }
    return item, q_text, ans_text


def run_once(worker_id: int = 1, submission_num: int = 1):
    data = fetch_session()
    session_id = data.get("session", {}).get("id")
    questions = data.get("questions", [])

    if not session_id or not questions:
        raise RuntimeError(f"Unexpected session response: {json.dumps(data, ensure_ascii=False)}")

    district, talukas = random.choice(DISTRICTS)
    taluka = random.choice(talukas)
    dialect = DISTRICT_DIALECT_MAP.get(district, "इतर (Other)")
    metadata = {
        "district": district,
        "taluka": taluka,
        "dialect": dialect,
        "ageGroup": random.choice(AGE_GROUPS),
        "gender": random.choice(GENDERS),
        "education": random.choice(EDUCATIONS),
        "isNativeSpeaker": "होय",
        "consentResearch": "true",
        "consentAI": "true",
        "consentTimestamp": datetime.now(timezone.utc).isoformat(),
    }

    # Generate all answers for this form in parallel so each submission takes ~20-30s
    with ThreadPoolExecutor(max_workers=min(len(questions), 4)) as q_pool:
        results = list(q_pool.map(lambda q: _answer_question(q, metadata), questions))

    responses_payload = [item for item, _, _ in results]
    result = submit_response(session_id, responses_payload, metadata)
    print(
        f"[W{worker_id} #{submission_num}] {district}/{taluka} | "
        f"session={session_id} -> {result}",
        flush=True,
    )


def main():
    if not NVIDIA_API_KEY:
        raise ValueError("Please set the NVIDIA_API_KEY environment variable (or add it to .env).")

    start_ts = time.monotonic()
    deadline = start_ts + MAX_DURATION_SECONDS
    lock = threading.Lock()
    state = {"claimed": 0, "completed": 0, "failed": 0}

    print(
        f"Starting job: target={NUM_SUBMISSIONS} submissions, "
        f"max_duration={MAX_DURATION_SECONDS // 60}m, workers={MAX_WORKERS}",
        flush=True,
    )

    def worker(worker_id: int):
        # Stagger workers at startup so requests don't burst together
        initial_stagger = random.uniform(0, 12)
        if time.monotonic() + initial_stagger >= deadline:
            return
        time.sleep(initial_stagger)

        while True:
            if time.monotonic() >= deadline:
                break
            with lock:
                if state["claimed"] >= NUM_SUBMISSIONS:
                    break
                state["claimed"] += 1
                sub_num = state["claimed"]

            try:
                run_once(worker_id=worker_id, submission_num=sub_num)
                with lock:
                    state["completed"] += 1
            except Exception as e:
                with lock:
                    state["failed"] += 1
                print(f"[W{worker_id} #{sub_num}] Error: {e}", flush=True)

            with lock:
                if state["claimed"] >= NUM_SUBMISSIONS:
                    break

            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            delay = min(random.uniform(MIN_DELAY_SECONDS, MAX_DELAY_SECONDS), remaining)
            if delay > 0:
                time.sleep(delay)

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        futures = [pool.submit(worker, wid) for wid in range(1, MAX_WORKERS + 1)]
        for f in futures:
            f.result()

    elapsed_min = (time.monotonic() - start_ts) / 60.0
    print(
        f"Job finished in {elapsed_min:.1f} min | "
        f"completed={state['completed']}, failed={state['failed']}, claimed={state['claimed']}",
        flush=True,
    )


if __name__ == "__main__":
    main()
