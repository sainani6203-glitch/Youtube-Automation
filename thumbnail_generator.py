import os
import requests
import html
import random
import time
import urllib.parse
from playwright.sync_api import sync_playwright
from config import READY_TO_REVIEW_DIR, PEXELS_API_KEY, OPENAI_API_KEY

try:
    from openai import OpenAI
    openai_thumbnail_client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None
except ImportError:
    openai_thumbnail_client = None

def format_title_into_lines(text: str, max_words_per_line: int = 5) -> list:
    """Splits a long thumbnail title into punchy multi-line chunks for high CTR."""
    words = text.split()
    lines = []
    current_line = []
    for word in words:
        current_line.append(word)
        if len(current_line) >= max_words_per_line:
            lines.append(" ".join(current_line))
            current_line = []
    if current_line:
        lines.append(" ".join(current_line))
    return lines[:4] # Allow up to 4 lines for rich meaningful text

def get_context_aware_emoji(category: str, title: str) -> str:
    """Selects a context-aware high-CTR emoji based on category or title content (supports English, Telugu, and Hindi keywords)."""
    cat_lower = category.lower()
    title_lower = title.lower()

    if "space" in cat_lower or "science" in cat_lower or any(w in title_lower for w in ["space", "mars", "black hole", "planet", "universe", "nasa", "earth", "ब्रह्मांड", "अंतरिक्ष", "ग्रह"]):
        return random.choice(["🌌", "🚀", "🪐", "🔭", "✨"])
    elif "ancient" in cat_lower or "mystery" in cat_lower or "mysteries" in cat_lower or any(w in title_lower for w in ["temple", "alayam", "secret", "rahasyam", "ancient", "pyramid", "history", "रहस्य", "सच", "पिरामिड", "मंदिर", "भयानक", "धोखा", "నిజం", "రహస్యం", "పిరమిడ్"]):
        return random.choice(["🏛️", "🗿", "🗝️", "🔍", "⚡", "😱"])
    elif "psychology" in cat_lower or "mind" in cat_lower or any(w in title_lower for w in ["mind", "brain", "psychology", "behavior", "people", "secret", "मन", "दिमाग", "मनोविज्ञान", "మెదడు"]):
        return random.choice(["🧠", "👁️", "🎭", "⚠️", "🤫"])
    else:
        return random.choice(["😱", "🤯", "🚨", "🔥", "💥", "🤫"])

def generate_thumbnail(title: str, category: str = "", output_path: str = None, vertical: bool = False, language: str = "Telugu") -> str:
    """
    Generates an ultra-attractive, high-CTR cinematic YouTube thumbnail with 100% topic-matched
    AI background (Pollinations.ai), Google Fonts 'Baloo 2' bold typography, Split-Color Keyword Pop,
    Randomized Multi-Position / Multi-Angle Layouts, Context-Aware Emojis, and Watermark Blocker.
    Supports both 16:9 landscape (long videos) and 9:16 vertical (shorts).
    """
    if not output_path:
        filename = "thumbnail_short.jpg" if vertical else "thumbnail.jpg"
        output_path = os.path.join(READY_TO_REVIEW_DIR, filename)

    output_path = os.path.abspath(output_path)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    width, height = (1080, 1920) if vertical else (1280, 720)

    # Check if title is a YouTube URL or Video ID
    yt_video_id = None
    if "youtu.be/" in title:
        yt_video_id = title.split("youtu.be/")[-1].split("?")[0].strip()
    elif "youtube.com/watch" in title and "v=" in title:
        parsed_url = urllib.parse.urlparse(title)
        query_params = urllib.parse.parse_qs(parsed_url.query)
        if "v" in query_params:
            yt_video_id = query_params["v"][0]
    elif len(title) == 11 and ("http" not in title and " " not in title):
        yt_video_id = title

    if yt_video_id:
        print(f"📥 Detected YouTube video ID/URL: '{yt_video_id}'. Fetching official YouTube video title...")  
        try:
            watch_url = f"https://www.youtube.com/watch?v={yt_video_id}"
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
            w_resp = requests.get(watch_url, headers=headers, timeout=5)
            if w_resp.status_code == 200:
                import re
                match = re.search(r'<title>(.*?)</title>', w_resp.text)
                if match:
                    raw_title = html.unescape(match.group(1))
                    if raw_title.endswith(" - YouTube"):
                        raw_title = raw_title[:-10]
                    title = raw_title.strip()
                    print(f"   -> Fetched YouTube Video Title: '{title}'")
        except Exception as e:
            print(f"[Warning] Could not fetch video title from YouTube: {e}")

    # Determine full meaningful regional title for the thumbnail & exact English topic subject for search
    clean_title = title.replace("#shorts", "").replace("#Shorts", "").strip()
    thumbnail_text = clean_title
    english_subject = ""
    if "|" in clean_title:
        parts = clean_title.split("|")
        thumbnail_text = parts[0].strip()  # Strictly regional language text
        english_subject = parts[1].strip() # English part for Pexels background search
    else:
        thumbnail_text = clean_title
        english_words = [word for word in clean_title.split() if all(ord(c) < 128 for c in word)]
        english_subject = " ".join(english_words)

    if thumbnail_text.endswith("..."):
        thumbnail_text = thumbnail_text[:-3].strip()

    thumbnail_line1 = ""
    thumbnail_line2 = ""

    # Use OpenAI GPT-4o-mini to generate 2 clear lines: Line 1 = Core Topic Name, Line 2 = Curiosity Hook + Emoji
    if openai_thumbnail_client:
        try:
            print(f"🤖 Generating 2-line Topic + Hook thumbnail text using OpenAI GPT-4o-mini for language: {language}...")
            response = openai_thumbnail_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": f"You are a YouTube expert designing a 2-line YouTube thumbnail in pure {language}.\nLine 1: The exact core topic or subject name (max 3-4 words).\nLine 2: A shocking curiosity hook or question with an emoji (max 3-4 words).\nFormat your response as exactly two lines: Line1\\nLine2. No quotes, no markdown."
                    },
                    {
                        "role": "user",
                        "content": clean_title
                    }
                ],
                temperature=0.7,
                max_tokens=40
            )
            ai_text = response.choices[0].message.content.strip()
            lines = [l.strip() for l in ai_text.split("\n") if l.strip()]
            if len(lines) >= 2:
                thumbnail_line1 = lines[0]
                thumbnail_line2 = lines[1]
                print(f"   -> AI Thumbnail Generated: Line 1='{thumbnail_line1}' | Line 2='{thumbnail_line2}'")
        except Exception as oai_err:
            print(f"[Warning] OpenAI 2-line thumbnail generation failed: {oai_err}")

    # Fallback if OpenAI wasn't used or failed
    if not thumbnail_line1 or not thumbnail_line2:
        words = thumbnail_text.split()
        mid = max(1, len(words) // 2)
        thumbnail_line1 = " ".join(words[:mid])
        thumbnail_line2 = " ".join(words[mid:])

    # Ensure context-aware high-CTR curiosity emoji on line 2
    all_emojis = ["😱", "🤯", "🚨", "🔥", "💥", "🌌", "🚀", "🪐", "🔭", "✨", "🏛️", "🗿", "🗝️", "🔍", "⚡", "🧠", "👁️", "🎭", "⚠️", "🤫"]
    if not any(e in thumbnail_line2 for e in all_emojis):
        context_emoji = get_context_aware_emoji(category, clean_title)
        thumbnail_line2 = f"{thumbnail_line2} {context_emoji}"

    title_lines = [thumbnail_line1, thumbnail_line2]

    ai_subject = english_subject if english_subject.strip() else (category if category else "mysterious cinematic subject")

    print(f"🔍 Thumbnail Subject Query (English): '{ai_subject}'")
    print(f"🏷️ Category: '{category}' -> Title Lines: {title_lines}")

    # 1. Generate & Download Ultra-Clear Photorealistic Topic-Matched Background
    bg_local_path = os.path.abspath(os.path.join(READY_TO_REVIEW_DIR, "temp_bg.jpg"))
    downloaded_bg = False

    # [Budget Optimization] Disabled DALL-E by default to save OpenAI credits.
    # To re-enable, change 'if False' to 'if openai_thumbnail_client:'
    if False:
        try:
            print(f"🎨 Generating cinematic thumbnail background using OpenAI (gpt-image-2) for: '{ai_subject}'...")
            dalle_prompt = f"An ultra-realistic cinematic documentary photography background about {ai_subject}. Professional National Geographic-style visual quality, dramatic but realistic lighting, high contrast, clear subject separation. Extremely detailed, 8k resolution, professional photography style, no text, no letters, no logos, unique composition."
            response = openai_thumbnail_client.images.generate(
                model="gpt-image-2",
                prompt=dalle_prompt,
                size="1024x1024",
                n=1
            )
            image_data = None
            if hasattr(response.data[0], 'b64_json') and response.data[0].b64_json:
                import base64
                image_data = base64.b64decode(response.data[0].b64_json)
            elif hasattr(response.data[0], 'url') and response.data[0].url:
                img_dl = requests.get(response.data[0].url, timeout=20)
                if img_dl.status_code == 200:
                    image_data = img_dl.content

            if image_data:
                with open(bg_local_path, "wb") as f:
                    f.write(image_data)
                downloaded_bg = True
                print(f"   -> [OpenAI AI Background Success]")
        except Exception as dalle_err:
            print(f"[Warning] OpenAI image generation failed, falling back to Pexels/Pollinations: {dalle_err}")

    # Try Pexels Photos API next if DALL-E didn't run
    if not downloaded_bg and PEXELS_API_KEY and PEXELS_API_KEY != "your_pexels_api_key_here":
        try:
            print(f"📥 Fetching background photo from Pexels for thumbnail: '{ai_subject}'...")
            headers = {"Authorization": PEXELS_API_KEY}
            pexels_url = f"https://api.pexels.com/v1/search?query={urllib.parse.quote(ai_subject)}&per_page=5" 
            p_resp = requests.get(pexels_url, headers=headers, timeout=10)
            if p_resp.status_code == 200:
                p_data = p_resp.json()
                photos = p_data.get("photos", [])
                if photos:
                    chosen_photo = random.choice(photos)
                    img_url = chosen_photo.get("src", {}).get("large2x") or chosen_photo.get("src", {}).get("large")
                    if img_url:
                        img_dl = requests.get(img_url, timeout=15)
                        if img_dl.status_code == 200:
                            with open(bg_local_path, "wb") as f:
                                f.write(img_dl.content)
                            downloaded_bg = True
                            print(f"   -> [Pexels Photo Success]")
        except Exception as p_err:
            print(f"[Warning] Pexels photo fetch failed: {p_err}")

    # Fallback to Pollinations.ai if neither provided a photo
    if not downloaded_bg:
        try:
            ai_prompt = f"extremely colorful vibrant glowing neon photography of {ai_subject}, bright vivid saturated colors, electric cyan and gold accents, crisp sharp focus, stunning viral YouTube thumbnail style, masterpiece"
            encoded_prompt = urllib.parse.quote(ai_prompt)
            bg_image_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1280&height=720&nologo=true&seed={random.randint(1000, 99999)}"
            print(f"📥 Downloading AI background image for thumbnail from Pollinations...")
            img_resp = requests.get(bg_image_url, timeout=15)
            if img_resp.status_code == 200:
                # Crop bottom 30 pixels to completely remove any rare watermark
                from PIL import Image
                import io
                img = Image.open(io.BytesIO(img_resp.content)).convert("RGB")
                w, h = img.size
                if h > 50:
                    img = img.crop((0, 0, w, h - 30))
                img.save(bg_local_path, "JPEG", quality=95)
                downloaded_bg = True
        except Exception as e:
            print(f"[Warning] Pollinations fallback failed: {e}")

    background_css = "#0f172a"
    if downloaded_bg and os.path.exists(bg_local_path):
        try:
            import base64
            with open(bg_local_path, "rb") as f:
                b64_data = base64.b64encode(f.read()).decode("utf-8")
            background_css = f"url('data:image/jpeg;base64,{b64_data}') center/cover no-repeat"
            os.remove(bg_local_path)
        except Exception as b64_err:
            print(f"[Warning] Base64 encoding failed: {b64_err}")

    # 2. Seed deterministic pseudo-randomness based on title hash so each video gets a unique layout style     
    title_seed = abs(hash(title))
    rng = random.Random(title_seed)

    vibrant_colors = [
        "#ffd700", # Electric Gold / Yellow
        "#00e5ff", # Neon Cyan
        "#ff3b30", # Electric Red
        "#39ff14", # Lime Green
        "#ff007f", # Hot Magenta
        "#ff6600"  # Neon Orange
    ]
    accent_color = rng.choice(vibrant_colors)

    # Randomly pick layout position: 'left', 'right', or 'center'
    layout_position = rng.choice(['left', 'right', 'center'])
    print(f"🎲 Randomized Layout Position: '{layout_position}' | Accent Color: {accent_color}")

    # Build HTML lines markup with randomized angles and offsets
    lines_html = ""
    for i, line in enumerate(title_lines):
        words = line.split()
        if len(words) > 1:
            base_words = " ".join(words[:-1])
            highlight_word = words[-1]
            formatted_line = f'{html.escape(base_words)} <span style="color: {accent_color}; text-shadow: 0 0 25px {accent_color}, 4px 4px 0px #000;">{html.escape(highlight_word)}</span>'
        else:
            formatted_line = f'<span style="color: {accent_color}; text-shadow: 0 0 25px {accent_color}, 4px 4px 0px #000;">{html.escape(line)}</span>'

        angle = rng.randint(-5, 5)
        offset = rng.randint(-20, 25)

        lines_html += f'<div class="line" style="transform: rotate({angle}deg); margin-left: {offset}px;">{formatted_line}</div>\n'

    # Configure CSS alignment based on layout position
    if layout_position == 'right':
        flex_align = "justify-content: flex-end; padding-right: 80px;"
        text_align = "text-align: right;"
        overlay_bg = "linear-gradient(270deg, rgba(5, 5, 12, 0.88) 0%, rgba(5, 5, 12, 0.50) 52%, rgba(0, 0, 0, 0.05) 100%);"
    elif layout_position == 'center':
        flex_align = "justify-content: center; padding-left: 0px;"
        text_align = "text-align: center;"
        overlay_bg = "radial-gradient(circle, rgba(5, 5, 12, 0.75) 0%, rgba(5, 5, 12, 0.90) 100%);"
    else: # 'left'
        flex_align = "justify-content: flex-start; padding-left: 80px;"
        text_align = "text-align: left;"
        overlay_bg = "linear-gradient(90deg, rgba(5, 5, 12, 0.88) 0%, rgba(5, 5, 12, 0.50) 52%, rgba(0, 0, 0, 0.05) 100%);"

    # 3. Render High-Resolution Thumbnail using Playwright with Watermark Blocker
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta charset="UTF-8">
    <link href="https://fonts.googleapis.com/css2?family=Baloo+2:wght@700;800&family=Noto+Sans+Telugu:wght@700;900&family=Noto+Sans+Devanagari:wght@700;900&display=swap" rel="stylesheet">
    <style>
      body {{
        margin: 0;
        width: {width}px;
        height: {height}px;
        background: #0f172a {background_css};
        position: relative;
        display: flex;
        {flex_align}
        align-items: center;
        font-family: 'Baloo 2', 'Noto Sans Telugu', 'Noto Sans Devanagari', sans-serif;
      }}
      .overlay {{
        position: absolute;
        top: 0; left: 0; width: 100%; height: 100%;
        background: {overlay_bg}
      }}
      .title-container {{
        position: relative;
        z-index: 10;
        max-width: {width - 250}px;
        {text_align}
        filter: drop-shadow(0 15px 35px rgba(0,0,0,0.9));
      }}
      .line {{
        font-size: {"82px" if vertical else "68px"};
        font-weight: 800;
        line-height: 1.15;
        margin: 14px 0;
        text-transform: uppercase;
        letter-spacing: 1.5px;
        color: #ffffff;
        text-shadow: 4px 4px 0px #000, -4px -4px 0px #000, 4px -4px 0px #000, -4px 4px 0px #000, 0px 8px 25px rgba(0,0,0,0.95);
        display: inline-block;
      }}
      /* Expanded Bulletproof Watermark Blocker at bottom-right corner */
      .watermark-blocker {{
        position: absolute;
        bottom: 0;
        right: 0;
        width: 380px;
        height: 90px;
        background: #05050c;
        z-index: 9999;
        border-top-left-radius: 20px;
      }}
    </style>
    </head>
    <body>
      <div class="overlay"></div>
      <div class="watermark-blocker"></div>
      <div class="title-container">
        {lines_html}
      </div>
    </body>
    </html>
    """

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={'width': width, 'height': height})
        page.set_content(html_content, wait_until="domcontentloaded")
        print("⏳ Waiting for AI image generation and rendering...")
        time.sleep(6)
        page.screenshot(path=output_path, type='jpeg', quality=95)
        browser.close()

    print(f"[Success] Context-Aware Emoji Thumbnail generated at: {output_path}")
    return output_path

if __name__ == "__main__":
    import sys
    title_arg = sys.argv[1] if len(sys.argv) > 1 else "పద్మనాభస్వామి ఆలయం రహస్యం"
    out_path = os.path.join(READY_TO_REVIEW_DIR, "thumbnail.jpg")
    generate_thumbnail(title_arg, "Ancient Mysteries", out_path)
    print(f"Thumbnail generated at: {out_path}")
