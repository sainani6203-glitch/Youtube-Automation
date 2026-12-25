import asyncio
import edge_tts
import os
import time
import re
from moviepy.editor import AudioFileClip, concatenate_audioclips
from gtts import gTTS

VOICE_MAP = {
    "en": "en-US-ChristopherNeural",     # Authoritative male voice for English
    "te": "te-IN-MohanNeural",           # Authoritative male voice for Telugu
    "hi": "hi-IN-SwaraNeural",           # Calm, mature, slightly deep female neural voice for Hindi (Mystery + Documentary)
    "english": "en-US-ChristopherNeural",
    "telugu": "te-IN-MohanNeural",
    "hindi": "hi-IN-SwaraNeural"
}

async def generate_voiceover_edge(text: str, output_audio_path: str, language: str = "en", video_type: str = "long"):
    """
    Generates speech audio using edge-tts neural voices in one continuous stream.
    """
    voice = VOICE_MAP.get(language.lower(), "en-US-ChristopherNeural")
    lang_lower = language.lower()
    if lang_lower in ["hi", "hindi"]:
        rate_str = "+3%"
        pitch_str = "+0Hz"
    elif lang_lower in ["te", "telugu"]:
        rate_str = "-2%"
        pitch_str = "-2Hz"
    else:
        rate_str = "+3%"
        pitch_str = "+0Hz"
    
    max_retries = 5
    for attempt in range(1, max_retries + 1):
        try:
            communicate = edge_tts.Communicate(text, voice, rate=rate_str, pitch=pitch_str)
            await communicate.save(output_audio_path)
            return output_audio_path
        except Exception as e:
            print(f"[Warning] edge-tts attempt {attempt} failed ({e}). Retrying...")
            if attempt < max_retries:
                await asyncio.sleep(3 * attempt)
    raise RuntimeError(f"All {max_retries} edge-tts attempts failed.")

def generate_voiceover_gtts_fallback(text: str, output_audio_path: str, language: str = "en"):
    """
    Fallback TTS using gTTS when edge-tts encounters network or 403 errors.
    """
    lang_code = language[:2].lower()
    if lang_code not in ["en", "te", "hi"]:
        lang_code = "en"
    print(f"[Info] Falling back to gTTS for language '{lang_code}'...")
    
    for attempt in range(1, 4):
        try:
            tts = gTTS(text=text, lang=lang_code, slow=False)
            tts.save(output_audio_path)
            return output_audio_path
        except Exception as e:
            print(f"[Warning] gTTS attempt {attempt} failed ({e}). Retrying...")
            time.sleep(1)
    raise RuntimeError("All gTTS attempts failed.")

def generate_voiceover_pyttsx3(text: str, output_audio_path: str, language: str = "en"):
    """
    100% free offline TTS using pyttsx3 (Windows SAPI5 / system voices).
    Explicitly prioritizes male voices.
    """
    print(f"[Info] Falling back to offline pyttsx3 TTS...")
    engine = pyttsx3.init()
    voices = engine.getProperty('voices')
    lang_code = language[:2].lower()
    
    chosen_voice = None
    # 1. Try to find a voice matching language AND explicitly male
    for voice in voices:
        v_info = (voice.name + " " + voice.id).lower()
        if lang_code in v_info or lang_code in [l.lower() for l in voice.languages]:
            if any(m in v_info for m in ["male", "david", "hemant", "ravi", "george", "microsoft david", "kumar"]):
                chosen_voice = voice.id
                break
                
    # 2. If no explicit male voice found, take any voice matching language
    if not chosen_voice:
        for voice in voices:
            v_info = (voice.name + " " + voice.id).lower()
            if lang_code in v_info or lang_code in [l.lower() for l in voice.languages]:
                chosen_voice = voice.id
                break
                
    if chosen_voice:
        engine.setProperty('voice', chosen_voice)
        
    engine.save_to_file(text, output_audio_path)
    engine.runAndWait()
    return output_audio_path

def generate_voiceover_openai(text: str, output_audio_path: str):
    """
    Fallback TTS using OpenAI Audio Speech API (`tts-1` with `onyx` deep male/neutral voice).
    """
    from config import OPENAI_API_KEY
    if not OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY not configured.")
    from openai import OpenAI
    client = OpenAI(api_key=OPENAI_API_KEY)
    print("[Info] Falling back to OpenAI TTS (onyx deep male voice)...")
    response = client.audio.speech.create(
        model="tts-1",
        voice="onyx",
        input=text
    )
    response.stream_to_file(output_audio_path)
    return output_audio_path

async def generate_voiceover(text: str, output_audio_path: str, language: str = "en", video_type: str = "long"):
    """
    Generates speech audio using edge-tts neural voices.
    Fallback chain: edge-tts retry -> OpenAI TTS (onyx natural male voice) -> pyttsx3 (Free Offline male voice) -> gTTS.
    """
    lang_lower = language.lower()
    try:
        await generate_voiceover_edge(text, output_audio_path, language, video_type)
        print(f"[Success] Generated voiceover via edge-tts: {output_audio_path}")
        return output_audio_path
    except Exception as e:
        print(f"[Warning] edge-tts failed ({e}). Attempting retry...")
        try:
            await asyncio.sleep(5)
            await generate_voiceover_edge(text, output_audio_path, language, video_type)
            print(f"[Success] Generated voiceover via edge-tts on retry: {output_audio_path}")
            return output_audio_path
        except Exception as e2:
            print(f"[Warning] edge-tts retry also failed ({e2}). Trying OpenAI TTS fallback (onyx human-like male voice)...")
            try:
                generate_voiceover_openai(text, output_audio_path)
                print(f"[Success] Generated voiceover via OpenAI TTS: {output_audio_path}")
                return output_audio_path
            except Exception as e3:
                print(f"[Warning] OpenAI TTS fallback failed ({e3}). Trying offline pyttsx3 fallback...")
                try:
                    generate_voiceover_pyttsx3(text, output_audio_path, language)
                    print(f"[Success] Generated voiceover via offline pyttsx3: {output_audio_path}")
                    return output_audio_path
                except Exception as e4:
                    print(f"[Warning] pyttsx3 fallback failed ({e4}). Falling back to gTTS...")
                    generate_voiceover_gtts_fallback(text, output_audio_path, language)
                    print(f"[Success] Generated voiceover via gTTS fallback: {output_audio_path}")
                    return output_audio_path

def create_voiceover_sync(text: str, output_audio_path: str, language: str = "en", video_type: str = "long"):
    """Synchronous wrapper for generate_voiceover"""
    asyncio.run(generate_voiceover(text, output_audio_path, language, video_type))

async def generate_voiceover_scenes_edge(scenes: list, output_audio_path: str, language: str = "en", video_type: str = "long"):
    voice = VOICE_MAP.get(language.lower(), "en-US-ChristopherNeural")
    lang_lower = language.lower()
    if lang_lower in ["hi", "hindi"]:
        rate_str = "+3%"
        pitch_str = "+0Hz"
    elif lang_lower in ["te", "telugu"]:
        rate_str = "-2%"
        pitch_str = "-2Hz"
    else:
        rate_str = "+3%"
        pitch_str = "+0Hz"
    
    temp_files = []
    audio_clips = []
    current_time = 0.0

    try:
        for idx, scene in enumerate(scenes):
            text = scene.get("text", "").strip()
            if not text:
                text = "."
            
            temp_clip_path = f"{output_audio_path}_scene_{idx}.mp3"
            temp_files.append(temp_clip_path)

            success = False
            for attempt in range(1, 4):
                try:
                    communicate = edge_tts.Communicate(text, voice, rate=rate_str, pitch=pitch_str)
                    await communicate.save(temp_clip_path)
                    if os.path.exists(temp_clip_path) and os.path.getsize(temp_clip_path) > 100:
                        success = True
                        break
                except Exception as e:
                    if attempt < 3:
                        await asyncio.sleep(1)

            if not success:
                # Fallback to gTTS for this scene if edge-tts fails
                from gTTS import gTTS
                lang_code = language[:2].lower()
                if lang_code not in ["en", "te", "hi"]:
                    lang_code = "en"
                gTTS(text=text, lang=lang_code, slow=False).save(temp_clip_path)

            clip = AudioFileClip(temp_clip_path)
            dur = clip.duration
            clip.close()

            scene["start_time"] = current_time
            scene["end_time"] = current_time + dur
            scene["duration"] = dur
            current_time = scene["end_time"]

            audio_clips.append(AudioFileClip(temp_clip_path))

        # Concatenate all audio clips into final output
        final_audio = concatenate_audioclips(audio_clips)
        final_audio.write_audiofile(output_audio_path, logger=None)
        final_audio.close()

        for c in audio_clips:
            try:
                c.close()
            except Exception:
                pass

    finally:
        for tf in temp_files:
            if os.path.exists(tf):
                try:
                    os.remove(tf)
                except Exception:
                    pass

    return output_audio_path

def generate_voiceover_scenes_openai(scenes: list, output_audio_path: str):
    """
    Fallback TTS using OpenAI Audio Speech API (`tts-1` with `onyx` deep male voice) for scenes.
    """
    from config import OPENAI_API_KEY
    if not OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY not configured.")
    from openai import OpenAI
    client = OpenAI(api_key=OPENAI_API_KEY)
    print("[Info] Falling back to OpenAI TTS (onyx deep male voice) for scenes...")
    
    full_text = " ".join([scene.get("text", "").strip() for scene in scenes if scene.get("text", "").strip()])
    if not full_text:
        full_text = "Welcome to the video."
        
    response = client.audio.speech.create(
        model="tts-1",
        voice="onyx",
        input=full_text
    )
    response.stream_to_file(output_audio_path)
    
    total_chars = sum(len(scene.get("text", "")) for scene in scenes)
    if total_chars == 0:
        total_chars = 1
        
    audio = AudioFileClip(output_audio_path)
    total_duration = audio.duration
    audio.close()
    
    current_time = 0.0
    for idx, scene in enumerate(scenes):
        text = scene.get("text", "")
        if idx == len(scenes) - 1:
            dur = max(1.0, total_duration - current_time)
        else:
            fraction = len(text) / total_chars if total_chars > 0 else (1.0 / len(scenes))
            dur = max(1.0, total_duration * fraction)
            
        scene["start_time"] = current_time
        scene["end_time"] = current_time + dur
        scene["duration"] = dur
        current_time = scene["end_time"]
        
    return output_audio_path

def generate_voiceover_scenes_pyttsx3(scenes: list, output_audio_path: str, language: str = "en"):
    print(f"[Info] Falling back to offline pyttsx3 TTS for scenes...")
    import pyttsx3
    engine = pyttsx3.init()
    voices = engine.getProperty('voices')
    lang_code = language[:2].lower()
    
    chosen_voice = None
    for voice in voices:
        v_info = (voice.name + " " + voice.id).lower()
        if lang_code in v_info or lang_code in [l.lower() for l in voice.languages]:
            if any(m in v_info for m in ["male", "david", "hemant", "ravi", "george", "microsoft david", "kumar"]):
                chosen_voice = voice.id
                break
    if not chosen_voice:
        for voice in voices:
            v_info = (voice.name + " " + voice.id).lower()
            if lang_code in v_info or lang_code in [l.lower() for l in voice.languages]:
                chosen_voice = voice.id
                break
    if chosen_voice:
        engine.setProperty('voice', chosen_voice)
        
    full_text = " ".join([scene.get("text", "").strip() for scene in scenes if scene.get("text", "").strip()])
    if not full_text:
        full_text = "Welcome to the video."
        
    engine.save_to_file(full_text, output_audio_path)
    engine.runAndWait()
    
    total_chars = sum(len(scene.get("text", "")) for scene in scenes)
    if total_chars == 0:
        total_chars = 1
        
    audio = AudioFileClip(output_audio_path)
    total_duration = audio.duration
    audio.close()
    
    current_time = 0.0
    for idx, scene in enumerate(scenes):
        text = scene.get("text", "")
        if idx == len(scenes) - 1:
            dur = max(1.0, total_duration - current_time)
        else:
            fraction = len(text) / total_chars if total_chars > 0 else (1.0 / len(scenes))
            dur = max(1.0, total_duration * fraction)
            
        scene["start_time"] = current_time
        scene["end_time"] = current_time + dur
        scene["duration"] = dur
        current_time = scene["end_time"]
        
    return output_audio_path

def generate_voiceover_scenes_gtts(scenes: list, output_audio_path: str, language: str = "en"):
    lang_code = language[:2].lower()
    if lang_code not in ["en", "te", "hi"]:
        lang_code = "en"
    print(f"[Info] Falling back to gTTS for scenes in language '{lang_code}'...")
    
    full_text = " ".join([scene.get("text", "").strip() for scene in scenes if scene.get("text", "").strip()])
    if not full_text:
        full_text = "Welcome to the video."
        
    success = False
    for attempt in range(1, 4):
        try:
            tts = gTTS(text=full_text, lang=lang_code, slow=False)
            tts.save(output_audio_path)
            success = True
            break
        except Exception as e:
            print(f"[Warning] gTTS scenes attempt {attempt} failed ({e}). Retrying...")
            time.sleep(1)
            
    if not success:
        raise RuntimeError("All gTTS attempts failed for scenes generation")
        
    total_chars = sum(len(scene.get("text", "")) for scene in scenes)
    if total_chars == 0:
        total_chars = 1
        
    audio = AudioFileClip(output_audio_path)
    total_duration = audio.duration
    audio.close()
    
    current_time = 0.0
    for idx, scene in enumerate(scenes):
        text = scene.get("text", "")
        if idx == len(scenes) - 1:
            dur = max(1.0, total_duration - current_time)
        else:
            fraction = len(text) / total_chars if total_chars > 0 else (1.0 / len(scenes))
            dur = max(1.0, total_duration * fraction)
            
        scene["start_time"] = current_time
        scene["end_time"] = current_time + dur
        scene["duration"] = dur
        current_time = scene["end_time"]
        
    return output_audio_path

async def generate_voiceover_scenes(scenes: list, output_audio_path: str, language: str = "en", video_type: str = "long"):
    try:
        await generate_voiceover_scenes_edge(scenes, output_audio_path, language, video_type)
        print(f"[Success] Generated synchronized voiceover scenes via edge-tts: {output_audio_path}")
        return output_audio_path
    except Exception as e:
        print(f"[Warning] edge-tts scenes generation failed ({e}). Attempting retry...")
        try:
            await asyncio.sleep(3)
            await generate_voiceover_scenes_edge(scenes, output_audio_path, language, video_type)
            print(f"[Success] Generated synchronized voiceover scenes via edge-tts on retry: {output_audio_path}")
            return output_audio_path
        except Exception as e2:
            print(f"[Warning] edge-tts retry also failed ({e2}). Trying OpenAI TTS fallback (onyx human-like male voice)...")
            try:
                generate_voiceover_scenes_openai(scenes, output_audio_path)
                print(f"[Success] Generated synchronized voiceover scenes via OpenAI TTS: {output_audio_path}")
                return output_audio_path
            except Exception as e3:
                print(f"[Warning] OpenAI TTS fallback failed ({e3}). Trying offline pyttsx3 fallback...")
                try:
                    generate_voiceover_scenes_pyttsx3(scenes, output_audio_path, language)
                    print(f"[Success] Generated synchronized voiceover scenes via offline pyttsx3: {output_audio_path}")
                    return output_audio_path
                except Exception as e4:
                    print(f"[Warning] pyttsx3 fallback failed ({e4}). Falling back to gTTS...")
                    generate_voiceover_scenes_gtts(scenes, output_audio_path, language)
                    print(f"[Success] Generated synchronized voiceover scenes via gTTS fallback: {output_audio_path}")
                    return output_audio_path

def create_voiceover_scenes_sync(scenes: list, output_audio_path: str, language: str = "en", video_type: str = "long"):
    """Synchronous wrapper for generate_voiceover_scenes with exact timing calculation"""
    asyncio.run(generate_voiceover_scenes(scenes, output_audio_path, language, video_type))

if __name__ == "__main__":
    print("Testing TTS Engine with fallback...")
    test_text = "Welcome to your daily dose of smart knowledge. ఇది అసలైన తెలుగు వాయిస్ టెస్ట్."
    test_path = "sample_voice.mp3"
    create_voiceover_sync(test_text, test_path, "te")
    print(f"Audio saved to {test_path}")
