import google.generativeai as genai
import json
import os
from config import GEMINI_API_KEY, OPENAI_API_KEY

try:
    from groq import Groq
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    groq_client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None
except ImportError:
    GROQ_API_KEY = None
    groq_client = None

try:
    from openai import OpenAI
    openai_client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None
except ImportError:
    openai_client = None

# Initialize local Ollama client (OpenAI compatible endpoint)
try:
    ollama_client = OpenAI(
        base_url="http://localhost:11434/v1",
        api_key="ollama"  # Ollama doesn't require a real API key
    )
except Exception:
    ollama_client = None

if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

def has_telugu_chars(text: str) -> bool:
    return any('\u0C00' <= c <= '\u0C7F' for c in text)

def generate_video_script(topic: str, video_type: str = "short", language: str = "English", linked_long_video_url: str = None, short_angle: str = "shocking_fact") -> dict:
    """
    Generates an engaging script, title, description, and keywords for stock search using Groq or Gemini.
    video_type: 'short' or 'long'
    language: target language (e.g. 'English', 'Telugu', 'Hindi')
    linked_long_video_url: optional long video URL to cross-promote in shorts
    short_angle: angle/focus for shorts ('shocking_fact' or 'hidden_truth') to ensure variety between daily shorts
    """
    script_lang_name = language.capitalize()
    if script_lang_name.lower() == "hindi":
        script_script_name = "pure Devanagari script (हिंदी लिपि) ONLY, with NO mixed English words"
        example_title = "इजिप्त के पिरामिडों का रहस्य"
    elif script_lang_name.lower() == "telugu":
        script_script_name = "pure Telugu script (తెలుగు లిపి) ONLY, with NO mixed English words"
        example_title = "ఈజిప్ట్ పిరమిడ్ల రహస్యం"
    else:
        script_script_name = "English script"
        example_title = "Amazing Cosmic Mystery Revealed"

    if video_type == "short":
        if script_lang_name.lower() == "telugu":
            cta_example = "ఇలాంటి ఆసక్తికరమైన విషయాలను ప్రతిరోజూ తెలుసుకోవాలంటే మన ఛానల్‌ను Subscribe చేయండి. కొత్త వీడియోలను మిస్ కాకుండా Bell Icon నొక్కి All Notifications ఎంచుకోండి. వీడియో నచ్చితే Like చేయండి, మీ అభిప్రాయాన్ని Comment చేయండి. రేపు మరో ఆసక్తికరమైన విషయంతో మళ్లీ కలుద్దాం!"
        elif script_lang_name.lower() == "hindi":
            cta_example = "ऐसे ही भारत के अनसुने रहस्यों और इतिहास से जुड़ी रोचक जानकारियों को हर दिन जानने के लिए हमारे चैनल को Subscribe करें। नई वीडियो की सूचना पाने के लिए Bell Icon दबाकर All Notifications चुनें। वीडियो पसंद आए तो Like करें और अपनी राय Comment में जरूर बताएं। कल फिर मिलेंगे एक और अनोखे रहस्य के साथ!"
        else:
            cta_example = "If you enjoyed this video, hit that Like button and subscribe for more amazing secrets!"

        # Add niche mandates for channels
        niche_mandate = ""
        if script_lang_name.lower() == "hindi":
            niche_mandate = """
        HINDI ANCIENT INDIA MYSTERIES NARRATIVE MANDATE (10-POINT RULES):
        1. Language & Writing Style: Use simple and natural Hindi in Devanagari script. Use conversational Hindi, avoiding unnecessary English words, Hinglish, and overly difficult Sanskrit-based vocabulary.
        2. Content Scope: Ancient India Mysteries, temples, archaeology, and historical documentaries. Explain historical evidence clearly; never present myths or unverified claims as proven facts.
        3. Shorts Timeline Structure (50-55 seconds):
           - 0–3 sec: Powerful curiosity-driven hook.
           - 3–25 sec: Clear and accurate explanation of the main topic (what, why, how, and historical significance).
           - 25–38 sec: Explanation of interesting facts and important details.
           - 38–45 sec: Strong conclusion or takeaway.
           - 45–55 sec: Short and natural CTA.
        4. Explanation Quality: Explain actual topics clearly and accurately. Give viewers useful information and knowledge. Do not simply ask questions throughout the Short. Avoid repetitive sentences and unnecessary suspense. Every sentence must provide useful information.
        5. Narration Tone & Style: Deep, calm, mysterious, informative, and natural human storytelling suitable for a mature male voice.
        """
        elif script_lang_name.lower() == "telugu":
            niche_mandate = """
        TELUGU DOCUMENTARY NARRATIVE MANDATE (10-POINT RULES):
        1. Language: Use 100% natural, pure Telugu in Telugu script. Avoid unnecessary English words, English mixing, and Hinglish. Use clear and natural Telugu pronunciation.
        2. Content Scope: Ancient history, mysterious places, temples, archaeology, and historical documentaries. (NOTE: Do NOT use world geography).
        3. Shorts Timeline Structure (50-55 seconds):
           - 0–3 sec: Powerful curiosity-driven hook.
           - 3–25 sec: Clear and accurate explanation of the main topic (what, why, how, and historical significance).
           - 25–38 sec: Explanation of interesting facts and important details.
           - 38–45 sec: Strong conclusion or takeaway.
           - 45–55 sec: Short and natural CTA.
        4. Explanation Quality: Explain actual topics clearly and accurately. Give viewers useful information and knowledge. Do not simply ask questions throughout the Short. Avoid repetitive sentences and unnecessary suspense. Every sentence must provide useful information. Use simple language that beginners can understand.
        5. Narration Tone & Style: Natural, mature male documentary voice. Curious, informative, engaging, and sounding like natural human storytelling.
        """

        cta_instruction = f"5. CTA (LAST 45-55 SECONDS ONLY): The final 10 seconds (45-55 seconds mark) MUST feature this exact short and natural CTA: \"{cta_example}\""
        mid_cta_instruction = ""
        
        angle_instruction = ""
        if short_angle == "shocking_fact":
            angle_instruction = "ANGLE MANDATE (Impossible Physics / Visual Mystery): Focus strictly on ONE single, mind-bending physical anomaly or engineering impossibility (e.g., how massive stones were moved, gravity-defying structures, or unexplained visual phenomena). Do NOT mention historical secrets or government cover-ups here."
        elif short_angle == "hidden_truth":
            angle_instruction = "ANGLE MANDATE (Hidden Cover-up / Bizarre Historical Secret): Focus strictly on ONE dark historical secret, eerie local legend, or what mainstream historians/governments are hiding about this topic. Do NOT mention engineering or physics mysteries here."
        elif short_angle == "unsolved_mystery":
            angle_instruction = "ANGLE MANDATE (Baffling Unanswered Question): Focus strictly on ONE specific, haunting piece of missing evidence that keeps investigators awake at night."
        elif short_angle == "bizarre_experiment":
            angle_instruction = "ANGLE MANDATE (Bizarre Anomaly): Focus strictly on ONE strange historical outlier or bizarre event that defies all logic."
        else:
            angle_instruction = "Focus on ONE fascinating scientific paradox or mind-bending perspective."

        language_instruction = f"The script narration text MUST be written entirely in pure {script_lang_name} using authentic {script_script_name}. ABSOLUTELY NO mixed English words or romanized English words in the narration text or subtitles." if script_lang_name.lower() in ["telugu", "hindi"] else f"The script narration text MUST be written entirely in {language}."

        prompt = f"""
        STORYTELLING & PACING MANDATE (THRILLER DOCUMENTARY STYLE): DO NOT write like a boring textbook or formal encyclopedia. Write like a master mystery documentary narrator (Netflix/NatGeo style) telling a gripping, dark, and mind-bending story directly to the viewer. Use conversational direct address, rhetorical questions, and intense narrative tension.
        PUNCTUATION & VOICE PACE MANDATE: Use short, punchy sentences with natural commas and periods (.) for a smooth, fluent, and continuous speech flow. Avoid excessive ellipses (...) or awkward word spacing that causes robotic AI pauses.
        
        {niche_mandate}
        
        Create a viral, high-retention YouTube Short script that clearly, directly, and thoroughly explains the core subject, facts, and mystery of the main topic: "{topic}".
        ZERO TEXTBOOK FACTS MANDATE: Do NOT include generic educational info. Only include bizarre anomalies, dark historical secrets, or science-defying mysteries that sound unbelievable.
        CLEAR TOPIC EXPLANATION MANDATE: The script MUST directly and vividly explain what "{topic}" is, its core details, and why it is astonishing. From the first second to the 55th second, the viewer must clearly understand the exact topic and learn its fascinating facts without any random tangents or vague fluff.
        BRAIN-BREAKING HOOK MANDATE: Start with a 2-second hook that immediately introduces the topic with an arresting statement or shocking reality about "{topic}".
        STRICT ANGLE SEPARATION & ANTI-REPETITION: This is part of a series. {angle_instruction} Ensure this script is 100% distinct from any other angle. No overlapping facts or sentences.
        
        CRITICAL MANDATE FOR MEANINGFUL TITLE: DO NOT copy any example title. Avoid vague clickbait. The title MUST be 100% meaningful, descriptive, and clearly state the exact core mystery or subject of the video. It MUST be strictly DUAL-LANGUAGE in this exact format: "[Regional {language} Title] | [English Title]". First write the title in authentic {language} script, followed by a pipe (|), and then the English title. For Hindi, use high-CTR curiosity triggers (e.g., रहस्य, हैरान, असंभव). Include "#shorts" at the end. Maximum 100 characters total.
        {language_instruction}
        Requirements (5 Viral Execution Steps):
        1. ZERO-SECOND HOOK: Start directly with an arresting, hard-hitting statement or shocking reality about the topic. NO slow intros, NO "hey guys", NO command words like "agu/apu". Jump straight into the mystery.
        2. DIRECT HARD-HITTING FACTS: Instead of listing multiple random points, explain ONE single deep core truth/proof powerfully and dynamically.
        3. FAST PACING & LENGTH: Keep total length STRICTLY around 110-130 words (approx 50-55 seconds when spoken, ensuring total duration is robustly close to 55 seconds while never exceeding 58 seconds) with punchy, fast-moving sentences.
        4. 10-12 VISUAL SCENES & KEYWORDS: Break the script into 10 to 12 dynamic scenes. For each scene, provide a distinct, high-impact visual search term IN ENGLISH (e.g., "ancient stone carving closeup dramatic lighting", "dark mysterious laboratory macro shot") for Pexels stock footage.
        {mid_cta_instruction}
        {cta_instruction}
        
        Return ONLY valid JSON in this exact format:
        {{
            "title": "Dual language title #shorts",
            "description": "Optimized SEO description including geography, ancient history, and mystery hashtags (#geography #ancienthistory #mysteriousplaces #earthfacts #shorts)",
            "scenes": [
                {{"text": "Hook sentence 1...", "visual_keyword": "keyword1"}},
                {{"text": "Sentence 2...", "visual_keyword": "keyword2"}},
                {{"text": "Sentence 3...", "visual_keyword": "keyword3"}},
                {{"text": "Sentence 4...", "visual_keyword": "keyword4"}},
                {{"text": "Sentence 5...", "visual_keyword": "keyword5"}},
                {{"text": "Sentence 6...", "visual_keyword": "keyword6"}},
                {{"text": "Sentence 7...", "visual_keyword": "keyword7"}},
                {{"text": "Sentence 8...", "visual_keyword": "keyword8"}},
                {{"text": "Sentence 9...", "visual_keyword": "keyword9"}},
                {{"text": "Sentence 10...", "visual_keyword": "keyword10"}}
            ]
        }}
        """
    else:
        duration_desc = "comprehensive 5 to 6 minute high-retention documentary script (~1100-1250 words across exactly 50 scenes for maximum cinematic engagement)"
        
        # Add niche mandates for channels
        if language.lower() == "telugu":
            niche_mandate = """
        TELUGU DOCUMENTARY NARRATIVE MANDATE (10-POINT RULES):
        1. Language: Use 100% natural, pure Telugu in Telugu script. Avoid unnecessary English words, English mixing, and Hinglish. Use clear and natural Telugu pronunciation.
        2. Content Scope: Ancient history, mysterious places, temples, archaeology, and historical documentaries. (NOTE: Do NOT use world geography).
        3. Documentary Style: Follow a National Geographic documentary storytelling style. Narration should feel cinematic, realistic, informative, and engaging. Never use a textbook style.
        4. Storytelling: Present historical information like an interesting documentary story. Build curiosity step by step using suspense and interesting discoveries.
        5. Explanation Quality: Explain every difficult historical or archaeological concept in simple Telugu with accurate facts and meaningful comparisons. Maintain logical flow.
        6. Narration Flow: Use natural human-like Telugu sentences with smooth connection between scenes, dynamic pacing, and short/medium-length sentences.
        7. Audience Engagement: Maintain curiosity throughout the video, introduce interesting facts at regular intervals.
        8. Ending: Finish with a memorable and informative conclusion connecting with the main topic.
        9. Factual Accuracy: Never invent historical facts, dates, or statistics. Verify claims and prioritize educational value over sensationalism.
        10. Final Quality Rule: Every video must feel like a professionally narrated Telugu educational documentary that is natural, suspenseful, and informative.
        """
        elif language.lower() == "hindi":
            niche_mandate = """
        HINDI ANCIENT INDIA MYSTERIES NARRATIVE MANDATE (10-POINT RULES):
        1. Language & Writing Style: Use simple and natural Hindi in Devanagari script. Use conversational Hindi, avoiding unnecessary English words and overly difficult vocabulary.
        2. Content Scope: Ancient India Mysteries, temples, archaeology, and historical documentaries. Explain historical evidence clearly; never present myths as proven facts.
        3. Documentary Narration Style: Netflix / National Geographic style. Make every video cinematic, mysterious, informative and engaging.
        4. Mystery-Based Storytelling: Build suspense gradually, reveal historical information step by step using archaeological evidence and records.
        5. Historical Accuracy: Prioritize verified historical evidence. Never invent dates or events. Clearly distinguish facts from legends.
        6. Narration Flow: Natural, human-like Hindi sentences with smooth transitions and simple explanations.
        7. Audience Retention: Introduce interesting facts and discoveries throughout the video.
        8. Ending Style: Memorable historical conclusion connecting to the central mystery.
        9. Voiceover Tone: Calm, confident, mysterious, deep, and engaging.
        10. Final Quality Standard: A professionally produced Hindi historical documentary that prioritizes storytelling and factual accuracy.
        """
        else:
            niche_mandate = """
        HISTORY & MYSTERY CHANNEL MANDATE: You are an expert documentary scriptwriter for a History and Mystery channel.
        - TONE: Professional National Geographic / Discovery Channel style. Simple, natural spoken target language.
        - FACT CHECK: Prioritize reliable, verified historical facts and archaeological evidence. No invented facts.
        - ENGAGEMENT: Maintain high tension/curiosity throughout.
        """

        structure_desc = """
        Requirements & Strict Structural Timings (Total 50 scenes exactly):
        1. 0–6 SECONDS (Scene 1): Powerful curiosity hook - Start directly with a hard-hitting, mind-bending statement.
        2. 6–24 SECONDS (Scenes 2-4): Mystery / Interesting Question - Introduce the core mystery or a question that hooks the viewer.
        3. 24–60 SECONDS (Scenes 5-10): Location & Background - Explain the historical context and location.
        4. MAIN SECTION (Scenes 11-40): Deep Storytelling & Facts - Explain the topic through immersive storytelling, surprising facts, and archaeological anomalies.
        5. THROUGHOUT: Sprinkle interesting questions and curiosity-loop hooks.
        6. ENDING (Scenes 41-50): Memorable Conclusion & Natural CTA - Resolution of the topic followed by a professional documentary-style subscribe request.
        """
        if language.lower() == "telugu":
            structure_desc += """
        CRITICAL MANDATE: The final scene (Scene 50) MUST feature this exact CTA: "ఇలాంటి ఆసక్తికరమైన విషయాలను ప్రతిరోజూ తెలుసుకోవాలంటే మన ఛానల్‌ను Subscribe చేయండి. కొత్త వీడియోలను మిస్ కాకుండా Bell Icon నొక్కి All Notifications ఎంచుకోండి. వీడియో నచ్చితే Like చేయండి, మీ అభిప్రాయాన్ని Comment చేయండి. రేపు మరో ఆసక్తికరమైన విషయంతో మళ్లీ కలుద్దాం!"
        """
        elif language.lower() == "hindi":
            structure_desc += """
        CRITICAL MANDATE: The final scene (Scene 50) MUST feature this exact CTA: "ऐसे ही भारत के अनसुने रहस्यों और इतिहास से जुड़ी रोचक जानकारियों को हर दिन जानने के लिए हमारे चैनल को Subscribe करें। नई वीडियो की सूचना पाने के लिए Bell Icon दबाकर All Notifications चुनें। वीडियो पसंद आए तो Like करें और अपनी राय Comment में जरूर बताएं। कल फिर मिलेंगे एक और अनोखे रहस्य के साथ!"
        """
        structure_desc += """
        7. STRICT 5-6 MINUTE LENGTH MANDATE: Exactly 50 scenes total. Each scene narration MUST be rich and substantial (~22-25 words per scene text), bringing the total word count strictly to 1100-1250 words.
        8. VISUAL KEYWORDS: Detailed cinematic prompts (e.g., "aerial drone shot of ancient temple sunset", "4k photorealistic ancient stone texture").
        """
        json_scenes_example = ",\n".join([f'                {{"text": "Sentence {i} (~22 words)...", "visual_keyword": "keyword{i}"}}' for i in range(1, 51)])

        prompt = f"""
        STORYTELLING & PACING MANDATE (THRILLER DOCUMENTARY STYLE): DO NOT write like a boring textbook. Write like a master mystery documentary narrator (Netflix/NatGeo style) telling a gripping story directly to the viewer.
        
        {niche_mandate}
        
        Create a rich, high-retention, and deeply engaging {duration_desc} focusing on ONE SINGLE specific topic/mystery: "{topic}".
        CRITICAL MANDATE FOR MEANINGFUL TITLE: The title MUST be strictly DUAL-LANGUAGE in this exact format: "[Regional {language} Title] | [English Title]".
        The description and script narration text MUST be written entirely in pure {script_lang_name} using authentic {script_script_name}. ABSOLUTELY NO mixed English words.
        
        {structure_desc}
        
        Return ONLY valid JSON in this exact format:
        {{
            "title": "Dual language title",
            "description": "Detailed SEO description including relevant hashtags (#ancienthistory #mysteriousplaces #archaeology #historicalmysteries)",
            "scenes": [
{json_scenes_example}
            ]
        }}
        """

    text_result = None

    max_tokens_val = 16384 if video_type == "long" else 8192

    def parse_json_safely(raw_text):
        cleaned = raw_text.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()
        import re
        cleaned = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', cleaned)
        
        # Try extracting JSON object via regex if there's surrounding text
        match = re.search(r'(\{[\s\S]*\})', cleaned)
        if match:
            extracted = match.group(1)
            try:
                return json.loads(extracted, strict=False)
            except Exception:
                pass

        try:
            return json.loads(cleaned, strict=False)
        except Exception as e:
            print(f"[Warning] JSON parse failed ({e}), attempting truncation repair...")
            last_brace = cleaned.rfind("}")
            if last_brace != -1:
                fixed = cleaned[:last_brace+1]
                if not fixed.endswith("]"):
                    if not fixed.strip().endswith("}"):
                        fixed = fixed[:fixed.rfind("}")] + "}"
                    fixed += "\n  ]\n}"
                try:
                    return json.loads(fixed, strict=False)
                except Exception:
                    pass
            raise e

    import time

    def run_openai():
        nonlocal text_result
        if text_result or not openai_client:
            return
        openai_models = ["gpt-4o-mini", "gpt-3.5-turbo"]
        for o_model in openai_models:
            success = False
            for attempt in range(2):
                try:
                    print(f"[Info] Generating script using OpenAI ({o_model}) [attempt {attempt+1}]...")
                    completion = openai_client.chat.completions.create(
                        model=o_model,
                        messages=[
                            {"role": "system", "content": "You are a professional YouTube scriptwriter and JSON generator. Return ONLY valid JSON."},
                            {"role": "user", "content": prompt}
                        ],
                        temperature=0.7,
                        max_tokens=max_tokens_val,
                        response_format={ "type": "json_object" }
                    )
                    text_result = completion.choices[0].message.content.strip()
                    print(f"[Success] Generated script via OpenAI ({o_model}).")
                    success = True
                    break
                except Exception as e:
                    print(f"[Note] OpenAI model '{o_model}' attempt {attempt+1} failed ({e})")
                    time.sleep(3)
            if success:
                break

    def run_groq():
        nonlocal text_result
        if text_result or not groq_client:
            return
        groq_models = [
            "qwen/qwen3.8-27b",
            "openai/gpt-oss-120b",
            "openai/gpt-oss-20b"
        ]
        for g_model in groq_models:
            success = False
            for attempt in range(2):
                try:
                    print(f"[Info] Generating script using Groq ({g_model}) [attempt {attempt+1}]...")
                    completion = groq_client.chat.completions.create(
                        model=g_model,
                        messages=[
                            {"role": "system", "content": "You are a professional YouTube scriptwriter and JSON generator. Return ONLY valid JSON."},
                            {"role": "user", "content": prompt}
                        ],
                        temperature=0.7,
                        max_tokens=max_tokens_val
                    )
                    text_result = completion.choices[0].message.content.strip()
                    print(f"[Success] Generated script via Groq ({g_model}).")
                    success = True
                    break
                except Exception as e:
                    print(f"[Note] Groq model '{g_model}' attempt {attempt+1} failed ({e})")
                    time.sleep(3)
            if success:
                break

    def run_gemini():
        nonlocal text_result
        if text_result or not GEMINI_API_KEY:
            return
        model_names = [
            "gemini-2.5-flash",
            "gemini-2.5-pro",
            "gemini-flash-latest",
            "gemini-pro-latest",
            "gemini-3.5-flash",
            "gemini-3.8-flash",
            "gemini-1.5-flash",
            "gemini-1.5-pro"
        ]
        response = None
        for m_name in model_names:
            success = False
            for attempt in range(2):
                try:
                    model = genai.GenerativeModel(m_name)
                    response = model.generate_content(
                        prompt,
                        generation_config=genai.types.GenerationConfig(max_output_tokens=max_tokens_val)
                    )
                    if response and response.text:
                        print(f"[Success] Used Gemini model: {m_name}")
                        success = True
                        break
                except Exception as e:
                    print(f"[Note] Model '{m_name}' attempt {attempt+1} failed ({e})")
                    time.sleep(3)
            if success:
                break
        if response and response.text:
            text_result = response.text.strip()

    if language.lower() == "hindi":
        # Hindi priority: Groq -> Gemini -> OpenAI
        run_groq()
        run_gemini()
        run_openai()
    else:
        # Telugu / Default priority: OpenAI -> Groq -> Gemini
        run_openai()
        run_groq()
        run_gemini()

    if not text_result:
        raise RuntimeError("All LLM providers (OpenAI, Groq, Gemini) reached quota limits or failed.")

    parsed_data = parse_json_safely(text_result)
    
    # Post-processing to ensure mandatory CTA is present
    if script_lang_name.lower() == "telugu":
        cta_text = "ఇలాంటి ఆసక్తికరమైన విషయాలను ప్రతిరోజూ తెలుసుకోవాలంటే మన ఛానల్‌ను Subscribe చేయండి. కొత్త వీడియోలను మిస్ కాకుండా Bell Icon నొక్కి All Notifications ఎంచుకోండి. వీడియో నచ్చితే Like చేయండి, మీ అభిప్రాయాన్ని Comment చేయండి. రేపు మరో ఆసక్తికరమైన విషయంతో మళ్లీ కలుద్దాం!"
    elif script_lang_name.lower() == "hindi":
        cta_text = "ऐसे ही भारत के अनसुने रहस्यों और इतिहास से जुड़ी रोचक जानकारियों को हर दिन जानने के लिए हमारे चैनल को Subscribe करें। नई वीडियो की सूचना पाने के लिए Bell Icon दबाकर All Notifications चुनें। वीडियो पसंद आए तो Like करें और अपनी राय Comment में जरूर बताएं। कल फिर मिलेंगे एक और अनोखे रहस्य के साथ!"
    else:
        cta_text = "If you enjoyed this video, hit that Like button and subscribe for more amazing secrets!"
        
    scenes = parsed_data.get("scenes", [])
    if scenes:
        last_scene_text = scenes[-1].get("text", "")
        # For Telugu, we enforce the exact long CTA provided by the user
        if script_lang_name.lower() == "telugu":
            if cta_text not in last_scene_text:
                if video_type == "long" and len(scenes) >= 50:
                    scenes[-1]["text"] = last_scene_text.strip() + " " + cta_text
                else:
                    scenes.append({
                        "text": cta_text,
                        "visual_keyword": "subscribe bell icon animation green screen"
                    })
        elif video_type == "short":
            keywords_check = ["subscribe", "సబ్స్క్రైబ్", "सब्सक्राइब", "లైక్", "लाइक"]
            has_cta = any(kw in last_scene_text.lower() for kw in keywords_check)
            if not has_cta:
                scenes.append({
                    "text": cta_text,
                    "visual_keyword": "subscribe bell icon animation green screen"
                })
            else:
                if cta_text not in last_scene_text:
                    scenes[-1]["text"] = last_scene_text.strip() + " " + cta_text
    else:
        parsed_data["scenes"] = [{
            "text": cta_text,
            "visual_keyword": "subscribe bell icon animation green screen"
        }]

    return parsed_data

def generate_fresh_topic(category_prompt: str, language: str = "English") -> str:
    """
    Generates a unique, fresh, and engaging topic under the given category using Groq or Gemini,
    avoiding previously used topics stored in topic_history.json.
    """
    history_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "topic_history.json")
    used_topics = []
    if os.path.exists(history_file):
        try:
            with open(history_file, "r", encoding="utf-8") as f:
                used_topics = json.load(f)
        except Exception:
            used_topics = []

    exclusion_list_str = ""
    if used_topics:
        recent_used = used_topics[-30:] # keep last 30 to avoid prompt bloating
        exclusion_list_str = f"CRITICAL: Do NOT repeat any of these recently used topics:\n" + "\n".join([f"- {t}" for t in recent_used])

    prompt = f"""
    Generate one unique, highly catchy, and viral YouTube video topic strictly under this category/theme: "{category_prompt}".
    The topic must be deeply focused on the given category (such as ancient civilizations, temples, architecture, archaeological discoveries, vedic science, scriptures, legends, historical mysteries, or earth wonders).
    STRICTLY FORBIDDEN: Do NOT generate topics about space, astronomy, planets, stars, galaxies, modern politics, sports, entertainment, celebrity gossip, psychology, dark psychology, human brain, mind control, or human behavior unless the category explicitly asks for it.
    The topic must be fresh, intriguing, and written entirely in {language}.
    {exclusion_list_str}
    Return ONLY the topic title as a plain string, with no extra formatting, quotes, or markdown.
    """

    topic_text = None

    def topic_openai():
        nonlocal topic_text
        if topic_text or not openai_client:
            return
        for o_model in ["gpt-4o", "gpt-4o-mini"]:
            try:
                print(f"[Info] Generating fresh topic using OpenAI ({o_model})...")
                completion = openai_client.chat.completions.create(
                    model=o_model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.85,
                    max_tokens=100
                )
                topic_text = completion.choices[0].message.content.strip()
                if topic_text:
                    print(f"[Success] Generated topic via OpenAI ({o_model}).")
                    break
            except Exception:
                continue

    def topic_groq():
        nonlocal topic_text
        if topic_text or not groq_client:
            return
        for g_model in ["qwen/qwen3.8-27b", "openai/gpt-oss-120b", "openai/gpt-oss-20b"]:
            success = False
            for attempt in range(2):
                try:
                    print(f"[Info] Generating fresh topic using Groq ({g_model})...")
                    completion = groq_client.chat.completions.create(
                        model=g_model,
                        messages=[{"role": "user", "content": prompt}],
                        temperature=0.85,
                        max_tokens=100
                    )
                    topic_text = completion.choices[0].message.content.strip()
                    success = True
                    break
                except Exception:
                    time.sleep(2)
            if success and topic_text:
                print(f"[Success] Generated topic via Groq ({g_model}).")
                break

    def topic_gemini():
        nonlocal topic_text
        if topic_text or not GEMINI_API_KEY:
            return
        for m_name in ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-flash-latest", "gemini-pro-latest", "gemini-3.5-flash", "gemini-3.8-flash"]:
            try:
                print(f"[Info] Generating fresh topic using Gemini ({m_name})...")
                model = genai.GenerativeModel(m_name)
                response = model.generate_content(prompt)
                if response and response.text:
                    topic_text = response.text.strip()
                    print(f"[Success] Generated topic via Gemini ({m_name}).")
                    break
            except Exception:
                continue

    if language.lower() == "hindi":
        topic_groq()
        topic_gemini()
        topic_openai()
    else:
        topic_openai()
        topic_groq()
        topic_gemini()

    # 4. Try Local Ollama as final fallback
    if not topic_text and ollama_client:
        try:
            completion = ollama_client.chat.completions.create(
                model="llama3",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.85,
                max_tokens=100
            )
            topic_text = completion.choices[0].message.content.strip()
        except Exception:
            pass

    if not topic_text:
        topic_text = category_prompt  # fallback to category name
    else:
        topic_text = topic_text.replace('"', '').strip()

    # Save to history
    if topic_text and topic_text not in used_topics:
        used_topics.append(topic_text)
        try:
            with open(history_file, "w", encoding="utf-8") as f:
                json.dump(used_topics, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[Warning] Could not save topic history: {e}")
        
    return topic_text

if __name__ == "__main__":
    print("Testing Script Generator...")
    try:
        script_data = generate_video_script("3 Amazing Psychology Tricks", "short")
        print(json.dumps(script_data, indent=2))
    except Exception as e:
        print(f"Error: {e}")
