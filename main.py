import os
import datetime
import json
from config import TOPIC_SCHEDULE, READY_TO_REVIEW_DIR, AUTOMATION_MODE, DEFAULT_LANGUAGE, CATEGORY_PLAYLISTS, BASE_DIR, get_category_theme
from script_generator import generate_video_script, generate_fresh_topic
from tts_engine import create_voiceover_scenes_sync
from media_fetcher import fetch_stock_video
from video_renderer import render_video
from youtube_uploader import upload_video_to_youtube, upload_caption, upload_thumbnail, add_video_to_playlist
from thumbnail_generator import generate_thumbnail

def generate_srt(scenes, srt_path):
    srt_lines = []
    for i, scene in enumerate(scenes, 1):
        text = scene.get("text", "")
        start_time = scene.get("start_time", 0.0)
        end_time = scene.get("end_time", start_time + 2.0)
        
        def format_time(seconds):
            hours = int(seconds // 3600)
            minutes = int((seconds % 3600) // 60)
            secs = int(seconds % 60)
            millis = int((seconds - int(seconds)) * 1000)
            return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"
            
        srt_lines.append(f"{i}\n{format_time(start_time)} --> {format_time(end_time)}\n{text}\n")
        
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write("\n".join(srt_lines))
    return srt_path

def run_pipeline(video_type: str = "short", custom_topic: str = None, language: str = DEFAULT_LANGUAGE, linked_long_video_url: str = None, short_angle: str = "shocking_fact", scheduled: bool = False):
    """
    Runs the automated video generation pipeline for a given video type ('short' or 'long') and language.
    """
    print("==================================================")
    print(f"🚀 Starting YouTube Automation Pipeline ({video_type.upper()} | {language})")
    print("==================================================")
    
    weekday = datetime.datetime.now().weekday()
    category_theme = get_category_theme(language, weekday)

    # 1. Determine Topic based on Day of Week or Custom Topic
    if custom_topic:
        topic = custom_topic
    else:
        print(f"📂 Today's Category: {category_theme}")
        try:
            topic = generate_fresh_topic(category_theme, language)
        except Exception as e:
            print(f"[Warning] Fresh topic generation failed: {e}")
            topic = category_theme
        
    print(f"🎯 Selected Topic for today: '{topic}'")
    
    # 2. Generate Script & Metadata via Gemini
    print(f"🤖 Step 1/4: Generating AI Script & Metadata ({language})...")
    try:
        script_data = generate_video_script(topic, video_type, language, linked_long_video_url, short_angle)
        print(f"   -> Title: {script_data.get('title')}")
        print(f"   -> Scenes count: {len(script_data.get('scenes', []))}")
    except Exception as e:
        print(f"[Error] Failed to generate script: {e}")
        return None

    # 3. Generate Voiceover Audio via TTS with exact scene synchronization
    print(f"🎙️ Step 2/4: Synthesizing Synchronized Voiceover Audio ({language})...")
    scenes = script_data.get("scenes", [])
    audio_filename = f"audio_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.mp3"
    audio_path = os.path.join(READY_TO_REVIEW_DIR, audio_filename)
    try:
        create_voiceover_scenes_sync(scenes, audio_path, language, video_type=video_type)
        print(f"   -> Audio saved: {audio_path}")
    except Exception as e:
        print(f"[Error] Failed to generate voiceover: {e}")
        return

    # Generate SRT Subtitles file using exact scene timestamps
    timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    srt_filename = f"captions_{timestamp}.srt"
    srt_path = os.path.join(READY_TO_REVIEW_DIR, srt_filename)
    try:
        generate_srt(scenes, srt_path)
        print(f"   -> Subtitles SRT saved: {srt_path}")
    except Exception as e:
        print(f"[Warning] Failed to generate SRT: {e}")

    # 4. Fetch Stock Video Clips for each scene
    print("🎬 Step 3/4: Fetching Stock Footage from Pexels...")
    video_clips_paths = []
    orientation = "portrait" if video_type == "short" else "landscape"
    
    for i, scene in enumerate(script_data.get("scenes", [])):
        keyword = scene.get("visual_keyword", "")
        # Ensure query is pure English for Pexels search
        if not keyword or any('\u0C00' <= c <= '\u0C7F' for c in keyword):
            keyword = "cinematic mysterious background moody lighting"
        
        clip_filename = f"clip_{i}_{timestamp}.mp4"
        print(f"   -> Fetching clip for query: '{keyword}'")
        clip_path = fetch_stock_video(keyword, orientation, clip_filename)
        if clip_path:
            video_clips_paths.append(clip_path)

    # 5. Render Final Video
    print("⚙️ Step 4/4: Rendering Final Video...")
    video_filename = f"YouTube_{video_type.capitalize()}_{timestamp}.mp4"
    final_video_path = os.path.join(READY_TO_REVIEW_DIR, video_filename)
    
    # Save metadata JSON alongside the video
    meta_filename = f"YouTube_{video_type.capitalize()}_{timestamp}.json"
    meta_path = os.path.join(READY_TO_REVIEW_DIR, meta_filename)
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(script_data, f, indent=2)

    try:
        render_video(
            audio_path=audio_path,
            video_clips_paths=video_clips_paths,
            output_path=final_video_path,
            video_type=video_type,
            title_text=script_data.get("title"),
            category=category_theme,
            scenes=script_data.get("scenes", []),
            language=language
        )
        print("==================================================")
        print(f"✅ Video rendered successfully!")
        print(f"   📁 File: {video_filename}")
        
        # Check automation mode
        if "fully" in AUTOMATION_MODE.lower():
            desc = script_data.get("description", "")
            if linked_long_video_url:
                desc += f"\n\n🔗 Watch the full detailed video here: {linked_long_video_url}"
                
            is_scheduled = os.environ.get("SCHEDULED_PUBLISH") == "true"
            video_id = None
            try:
                if is_scheduled:
                    print("🚀 Fully-automated batch mode: Uploading with scheduled publishing...")
                    now_utc = datetime.datetime.utcnow()
                    
                    # Language-specific & type-specific schedule timing (IST converted to UTC):
                    # Hindi channel -> Evening prime time: 7:30 PM IST (14:00 UTC)
                    # Telugu channel:
                    #   - Long Video: 7:00 PM IST = 13:30 UTC
                    #   - Short 1 (shocking_fact): 11:00 AM IST = 05:30 UTC
                    #   - Short 2 (hidden_truth): 4:00 PM IST = 10:30 UTC
                    if language.lower() in ["hi", "hindi"]:
                        if video_type == "long":
                            publish_dt = now_utc.replace(hour=14, minute=0, second=0, microsecond=0)
                            print(f"⏰ Hindi Long Video scheduled for prime time: 7:30 PM IST (14:00 UTC)")
                        elif short_angle == "shocking_fact":
                            publish_dt = now_utc.replace(hour=4, minute=0, second=0, microsecond=0)
                            print(f"⏰ Hindi Short 1 (Shocking Fact) scheduled for: 9:30 AM IST (04:00 UTC)")
                        elif short_angle == "hidden_truth":
                            publish_dt = now_utc.replace(hour=7, minute=30, second=0, microsecond=0)
                            print(f"⏰ Hindi Short 2 (Hidden Truth) scheduled for: 1:00 PM IST (07:30 UTC)")
                        elif short_angle == "unsolved_mystery":
                            publish_dt = now_utc.replace(hour=11, minute=0, second=0, microsecond=0)
                            print(f"⏰ Hindi Short 3 (Unsolved Mystery) scheduled for: 4:30 PM IST (11:00 UTC)")
                        else:
                            publish_dt = now_utc.replace(hour=15, minute=0, second=0, microsecond=0)
                            print(f"⏰ Hindi Short 4 (Bizarre Experiment) scheduled for: 8:30 PM IST (15:00 UTC)")
                    else:
                        if video_type == "long":
                            publish_dt = now_utc.replace(hour=13, minute=30, second=0, microsecond=0)
                            print(f"⏰ Telugu Long Video scheduled for: 7:00 PM IST (13:30 UTC)")
                        elif short_angle == "shocking_fact":
                            publish_dt = now_utc.replace(hour=5, minute=30, second=0, microsecond=0)
                            print(f"⏰ Telugu Short 1 (Shocking Fact) scheduled for: 11:00 AM IST (05:30 UTC)")
                        else:
                            publish_dt = now_utc.replace(hour=10, minute=30, second=0, microsecond=0)
                            print(f"⏰ Telugu Short 2 (Hidden Truth) scheduled for: 4:00 PM IST (10:30 UTC)")

                    if now_utc >= publish_dt:
                        publish_dt += datetime.timedelta(days=1)
                    publish_at_str = publish_dt.strftime("%Y-%m-%dT%H:%M:%SZ")

                    video_id = upload_video_to_youtube(
                        video_path=final_video_path,
                        title=script_data.get("title"),
                        description=desc,
                        privacy_status="private",
                        language=language,
                        publish_at=publish_at_str
                    )
                else:
                    print("🚀 Manual run mode: Uploading directly as public...")
                    video_id = upload_video_to_youtube(
                        video_path=final_video_path,
                        title=script_data.get("title"),
                        description=desc,
                        privacy_status="public",
                        language=language
                    )
            except Exception as upload_err:
                print(f"[Warning] YouTube upload failed (OAuth token expired or network error?): {upload_err}")
                print(f"🛡️ OFFLINE RENDER FALLBACK: Video rendered successfully and saved locally for later upload: {final_video_path}")
                video_id = None
            
            # Add video to category playlist automatically (Long videos only)
            if video_id and video_type == "long":
                weekday = datetime.datetime.now().weekday()
                category_theme = get_category_theme(language, weekday)
                playlists_map = CATEGORY_PLAYLISTS
                if isinstance(playlists_map.get(language), dict):
                    playlist_id = playlists_map.get(language, {}).get(category_theme, "")
                else:
                    playlist_id = playlists_map.get(category_theme, "")

                if playlist_id and "REPLACE_WITH" not in playlist_id:
                    add_video_to_playlist(video_id, playlist_id, language=language)
                else:
                    print(f"[Note] Playlist ID for category '{category_theme}' ({language}) not configured in config.py.")

            # Upload Subtitles / Captions (.srt) to YouTube
            if video_id and os.path.exists(srt_path):
                lang_code = {"english": "en", "telugu": "te", "hindi": "hi"}.get(language.lower(), "en")
                upload_caption(video_id, srt_path, lang_code, language=language)

            # Generate and upload Custom Thumbnail for Long & Short Videos
            thumb_path = None
            if video_id:
                import time
                print("⏳ Waiting 15 seconds for video processing before uploading thumbnail...")
                time.sleep(15)
                weekday = datetime.datetime.now().weekday()
                category_theme = get_category_theme(language, weekday)
                is_vertical = (video_type == "short")
                thumb_path = generate_thumbnail(script_data.get("title"), category=category_theme, vertical=is_vertical, language=language)
                upload_thumbnail(video_id, thumb_path, language=language)

            # Save to pending_uploads.json (handles both successful uploads and offline renders)
            pending_file = os.path.join(BASE_DIR, "pending_uploads.json")
            pending_data = []
            if os.path.exists(pending_file):
                try:
                    with open(pending_file, "r") as f:
                        pending_data = json.load(f)
                except: pending_data = []
            
            is_scheduled_run = os.environ.get("SCHEDULED_PUBLISH") == "true"
            desc_text = script_data.get("description", "")
            if linked_long_video_url:
                desc_text += f"\n\n🔗 Watch the full detailed video here: {linked_long_video_url}"

            pending_data.append({
                "video_id": video_id,
                "language": language,
                "timestamp": datetime.datetime.now().isoformat(),
                "retry_count": 0,
                "upload_params": {
                    "video_path": final_video_path,
                    "title": script_data.get("title"),
                    "description": desc_text,
                    "privacy_status": "private" if is_scheduled_run else "public",
                    "publish_at": publish_at_str if is_scheduled_run else None,
                    "language": language
                },
                "files": [final_video_path, meta_path, audio_path, srt_path] + ([thumb_path] if thumb_path else []) + (video_clips_paths or [])
            })
            
            with open(pending_file, "w") as f:
                json.dump(pending_data, f, indent=4)

            if video_id:
                print(f"✅ Video info saved to pending_uploads.json for monitoring.")
                print(f"✅ Video preserved in storage: {final_video_path}")
                print(f"ℹ️  Automatic cleanup will occur after YouTube processing is confirmed (usually 30-60 mins).")
                return f"https://youtu.be/{video_id}"
            else:
                print(f"📦 Offline render queued successfully in pending_uploads.json. Will upload automatically once token is refreshed.")
                return None
                
            # Original cleanup code commented out:
            # if video_id:
            #     print("🧹 Cleaning up local storage (deleting local video, audio, stock clips, metadata, and subtitle files)...")
            #     files_to_clean = [final_video_path, meta_path, audio_path, srt_path]
            #     if thumb_path:
            #         files_to_clean.append(thumb_path)
            #     if video_clips_paths:
            #         files_to_clean.extend(video_clips_paths)
            #     for p in files_to_clean:
            #         if p and os.path.exists(p):
            #             try:
            #                 os.remove(p)
            #                 print(f"   -> Deleted local file: {os.path.basename(p)}")
            #             except Exception as e:
            #                 print(f"[Warning] Could not delete {p}: {e}")
                            
            #     return f"https://youtu.be/{video_id}"
        else:
            print(f"🛡️ Mode: SEMI-AUTOMATED. Video saved in: {READY_TO_REVIEW_DIR}")
            print("   (To enable 100% auto-upload, set AUTOMATION_MODE=fully-automated in .env)")
        print("==================================================")
    except Exception as e:
        print(f"[Error] Failed to render or upload video: {e}")
    return None

if __name__ == "__main__":
    import sys
    v_type = "short"
    custom_t = None
    lang_arg = DEFAULT_LANGUAGE
    if len(sys.argv) > 1:
        v_type = sys.argv[1] # 'short' or 'long'
    if len(sys.argv) > 2:
        custom_t = sys.argv[2]
    if len(sys.argv) > 3:
        lang_arg = sys.argv[3]
        
    run_pipeline(video_type=v_type, custom_topic=custom_t, language=lang_arg)
