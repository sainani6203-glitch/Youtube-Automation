import time
import datetime
import os
from main import run_pipeline
from generate_default_bgm import create_default_bgm
from script_generator import generate_fresh_topic
from config import TOPIC_SCHEDULE, LANGUAGES, BASE_DIR, get_category_theme
from monitor_uploads import monitor_and_cleanup
from comment_manager import check_and_reply_channel

def run_daily_batch():
    print("==================================================")
    print(f"🌟 Starting OmniDaily 1-Long & 2-Shorts Daily Batch Across Languages: {LANGUAGES}")
    print("==================================================")

    # 1. Clean up any leftover processed videos from previous days first
    print("🧹 Checking for any previously pending videos to clean up...")
    monitor_and_cleanup()

    # 2. Check and auto-reply to viewer comments across all channels
    print("💬 Checking and auto-replying to viewer comments...")
    for language in LANGUAGES:
        try:
            check_and_reply_channel(language=language)
        except Exception as e:
            print(f"[Warning] Comment check/reply failed for {language}: {e}")

    # Ensure default BGM exists
    create_default_bgm()

    weekday = datetime.datetime.now().weekday()

    for idx, language in enumerate(LANGUAGES):
        print(f"\n==================================================")
        print(f"🌍 Processing Language Batch: {language}")
        print(f"==================================================")
        
        category_theme = get_category_theme(language, weekday)
        print(f"📂 Today's Category ({language}): {category_theme}")

        try:
            today_topic = generate_fresh_topic(category_theme, language)
            print(f"🎯 Generated Fresh Topic ({language}): {today_topic}")
        except Exception as e:
            print(f"[Warning] Fresh topic generation failed for {language}, using category theme: {e}")
            today_topic = category_theme

        # 1. Generate Daily Long Video First (Published at 3:30 PM IST) and capture its URL
        print(f"\n--- Generating Daily Long Video ({language}): {today_topic} ---")
        long_url = None
        try:
            long_url = run_pipeline(video_type="long", custom_topic=today_topic, language=language)
            if not long_url:
                print(f"[Warning] Long video pipeline for {language} returned no URL. Continuing with shorts...")
            else:
                print(f"[Success] Long video published successfully ({language}): {long_url}")
        except Exception as e:
            print(f"[Error] Long video failed for {language}: {e}")

        # Spacing interval between shorts (10 minutes = 600 seconds locally, 30 seconds in CI to prevent timeout exit code 143)
        if os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS"):
            SHORT_SPACING_SECONDS = 30
        else:
            SHORT_SPACING_SECONDS = 600

        # Determine short angles based on language (4 for Hindi, 2 for others)
        if language.lower() == "hindi":
            short_angles = [
                "shocking_fact",
                "hidden_truth",
                "unsolved_mystery",
                "bizarre_experiment"
            ]
        else:
            short_angles = [
                "shocking_fact",
                "hidden_truth"
            ]

        # 2. Generate and upload Shorts linked to the Long Video
        total_shorts = len(short_angles)
        for i, angle in enumerate(short_angles, 1):
            print(f"\nWaiting {SHORT_SPACING_SECONDS // 60} minutes before uploading Short {i}/{total_shorts} ({language} - {angle})...\n")
            time.sleep(SHORT_SPACING_SECONDS)

            print(f"--- Generating Short {i}/{total_shorts} [{angle}] ({language}): {today_topic} ---")
            try:
                short_res = run_pipeline(
                    video_type="short",
                    custom_topic=today_topic,
                    language=language,
                    linked_long_video_url=long_url,
                    short_angle=angle
                )
                if not short_res:
                    print(f"[Warning] Short {i} pipeline for {language} returned no result, but continuing batch...")
                else:
                    print(f"[Success] Short {i}/{total_shorts} published successfully ({language}).")
            except Exception as e:
                print(f"[Error] Short {i}/{total_shorts} failed for {language}: {e}")
                continue

        # Force Python garbage collection to free memory immediately after language batch completes
        import gc
        gc.collect()
        print(f"🧹 Garbage collection completed for language batch: {language}")

    print("==================================================")
    print("✅ OmniDaily Multi-Language Daily Batch Completed!")
    print("==================================================")

if __name__ == "__main__":
    run_daily_batch()
