import time
import datetime
import os
from main import run_pipeline
from generate_default_bgm import create_default_bgm
from script_generator import generate_fresh_topic
from config import get_category_theme
from monitor_uploads import monitor_and_cleanup
from comment_manager import check_and_reply_channel

def run_hindi_batch():
    print("==================================================")
    print("🌟 Starting Hindi Channel Daily Batch (1 Long & 4 Shorts)")
    print("==================================================")

    # 1. Clean up any leftover pending uploads
    monitor_and_cleanup()
    
    # 2. Check and reply to comments on Hindi channel
    try:
        check_and_reply_channel(language="Hindi")
    except Exception as e:
        print(f"[Warning] Comment check/reply failed for Hindi: {e}")

    # Ensure default BGM exists
    create_default_bgm()

    weekday = datetime.datetime.now().weekday()
    language = "Hindi"
    
    category_theme = get_category_theme(language, weekday)
    print(f"📂 Today's Category ({language}): {category_theme}")

    try:
        today_topic = generate_fresh_topic(category_theme, language)
        print(f"🎯 Generated Fresh Topic ({language}): {today_topic}")
    except Exception as e:
        print(f"[Warning] Fresh topic generation failed for {language}: {e}")
        today_topic = category_theme

    # 1. Generate Hindi Long Video
    print(f"\n--- Generating Daily Long Video ({language}): {today_topic} ---")
    long_url = None
    try:
        long_url = run_pipeline(video_type="long", custom_topic=today_topic, language=language)
        if not long_url:
            print(f"[Warning] Long video pipeline for {language} returned no URL.")
        else:
            print(f"[Success] Long video published successfully ({language}): {long_url}")
    except Exception as e:
        print(f"[Error] Long video failed for {language}: {e}")

    # 2. Generate Hindi Shorts (4 angles)
    short_angles = [
        "shocking_fact",
        "hidden_truth",
        "unsolved_mystery",
        "bizarre_experiment"
    ]

    total_shorts = len(short_angles)
    for i, angle in enumerate(short_angles, 1):
        print(f"\n--- Generating Short {i}/{total_shorts} [{angle}] ({language}): {today_topic} ---\n")
        try:
            short_res = run_pipeline(
                video_type="short",
                custom_topic=today_topic,
                language=language,
                linked_long_video_url=long_url,
                short_angle=angle
            )
            if not short_res:
                print(f"[Warning] Short {i} pipeline for {language} returned no result.")
            else:
                print(f"[Success] Short {i}/{total_shorts} published successfully ({language}).")
        except Exception as e:
            print(f"[Error] Short {i}/{total_shorts} failed for {language}: {e}")
            continue
        
        # Wait 30 seconds between shorts
        time.sleep(30)

    print("==================================================")
    print("✅ Hindi Channel Daily Batch Completed!")
    print("==================================================")

if __name__ == "__main__":
    run_hindi_batch()
