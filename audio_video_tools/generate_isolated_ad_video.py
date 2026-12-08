#!/usr/bin/env python3

import argparse
import subprocess
import os
import sys
import urllib.request
from pathlib import Path

CONTACT_EMAIL = "kyle95wm@gmail.com"

def get_runtime(audio_file):
    """Return the audio file's duration as H:MM:SS (or M:SS), or a placeholder if ffprobe fails."""
    try:
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(audio_file)],
            capture_output=True, text=True, check=True,
        )
        total = int(round(float(result.stdout.strip())))
    except Exception:
        return "[Insert Runtime Here]"
    hours, rem = divmod(total, 3600)
    minutes, seconds = divmod(rem, 60)
    return f"{hours}:{minutes:02d}:{seconds:02d}" if hours else f"{minutes}:{seconds:02d}"

def generate_youtube_info(title_line, subtitle_line, footer_line, sample=None, audio_file=None):
    clean_title = subtitle_line.strip()
    runtime = get_runtime(audio_file) if audio_file else "[Insert Runtime Here]"
    if sample:
        sync_note = f"\n🔉 The first {SAMPLE_SECONDS} seconds include a quiet sample of the original audio so you can line up your copy with the narration.\n"
        audio_disclaimer = f"AD narration only. No video is included, and original audio is limited to a brief {SAMPLE_SECONDS}-second sync reference"
    else:
        sync_note = ""
        audio_disclaimer = "Contains AD narration only. No video or original audio is included"
    print("\n======================")
    print(f"Title:\nIsolated Audio Description Track – {clean_title}\n")

    print("Description:")
    print(f"""
🎧 Standalone Audio Description (AD) narration for *{clean_title}*, created as an independent accessibility project for blind and low-vision audiences.

🎬 To use: start this track at the same time as your own copy. Synced to a common version (runtime: {runtime}).
{sync_note}
🗣️ {audio_disclaimer}.

🎙️ Written, narrated and produced by Kyle Warwick-Mathieu. Mixed for headphone playback.

📅 This track was originally recorded on [Insert Date Here]

---
Disclaimer: This is a personal, non-commercial project. It is not affiliated with, endorsed by, or produced for the rights holders, distributors, or any employer, studio, or client. Rights holders with concerns can contact me at {CONTACT_EMAIL} before filing a takedown, and I'll act promptly.

#AudioDescription #{clean_title.replace(' ', '')} #Accessibility #DescribedVideo #BlindCinema #ADTrack #AccessibleMedia
""")

    print("Tags:")
    print(f"audio description, {clean_title.lower()}, described video, accessibility, ad narration, ad track, blind audio, accessible cinema, isolated audio description")
    print("======================\n")

SAMPLE_SECONDS = 15
SAMPLE_GAIN_DB = -20

def generate_video(audio_file, title_line, subtitle_line, footer_line, output_file, image=None, sample=None):
    subtitle_line = subtitle_line.replace("'", "\\'")
    footer_line = footer_line.replace("'", "\\'")
    title_line = title_line.replace("'", "\\'")

    cmd = ["ffmpeg"]
    if image:
        cmd += ["-loop", "1", "-i", str(image)]
        video_filter = (
            "scale=1920:1080:force_original_aspect_ratio=decrease,"
            "pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1"
        )
    else:
        cmd += ["-f", "lavfi", "-i", "color=c=black:s=1920x1080"]
        video_filter = (
            f"drawtext=font=Arial:text='{title_line}':fontsize=48:fontcolor=white:x=(w-text_w)/2:y=400,"
            f"drawtext=font=Arial:text='{subtitle_line}':fontsize=36:fontcolor=white:x=(w-text_w)/2:y=500,"
            f"drawtext=font=Arial:text='{footer_line}':fontsize=24:fontcolor=gray:x=(w-text_w)/2:y=580"
        )
    cmd += ["-i", audio_file]
    if sample:
        # Play the start of the original mix quietly under the narration as a sync reference
        cmd += [
            "-i", str(sample),
            "-filter_complex",
            f"[2:a]atrim=0:{SAMPLE_SECONDS},asetpts=PTS-STARTPTS,"
            f"volume={SAMPLE_GAIN_DB}dB,afade=t=out:st={SAMPLE_SECONDS - 1}:d=1[s];"
            "[1:a][s]amix=inputs=2:duration=first:normalize=0[a]",
            "-map", "0:v",
            "-map", "[a]",
        ]
    cmd += [
        "-vf", video_filter,
        "-c:v", "libx264",
        "-tune", "stillimage",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        "-pix_fmt", "yuv420p",
        output_file
    ]

    subprocess.run(cmd)
    generate_youtube_info(title_line, subtitle_line, footer_line, sample=sample, audio_file=audio_file)

def process_directory(input_dir, title_line, footer_line, output_dir, image=None, sample=None):
    for audio_path in sorted(Path(input_dir).glob("*.wav")):
        name = audio_path.stem
        subtitle_line = name.replace("_", " ")
        output_file = os.path.join(output_dir, f"{name}.mp4")
        print(f"\nProcessing: {audio_path.name} → {output_file}")
        generate_video(str(audio_path), title_line, subtitle_line, footer_line, output_file, image=image, sample=sample)

def check_for_updates(script_path):
    url = "https://raw.githubusercontent.com/kyle95wm/audiodescription-tools/refs/heads/main/audio_video_tools/generate_isolated_ad_video.py"
    try:
        with urllib.request.urlopen(url) as response:
            latest_code = response.read().decode("utf-8")
        with open(script_path, "r") as current_file:
            current_code = current_file.read()
        if current_code.strip() != latest_code.strip():
            print("\nAn updated version of this script is available.")
            choice = input("Do you want to overwrite this file with the latest version? (y/n): ").strip().lower()
            if choice == "y":
                with open(script_path, "w") as current_file:
                    current_file.write(latest_code)
                print("Script updated. Please re-run it.")
                sys.exit(0)
            else:
                print("Continuing with current version...")
    except Exception as e:
        print(f"Could not check for updates: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create an isolated audio description video.")
    parser.add_argument("--image", type=Path, help="Use this image as the video background without text overlays.")
    parser.add_argument("--sample", type=Path, help=f"Mix the first {SAMPLE_SECONDS} seconds of this file (e.g. the original movie audio) under the narration at {SAMPLE_GAIN_DB} dB as a sync reference.")
    args = parser.parse_args()
    if args.image is not None and not args.image.is_file():
        parser.error(f"Image file not found: {args.image}")
    if args.sample is not None and not args.sample.is_file():
        parser.error(f"Sample file not found: {args.sample}")

    check_for_updates(__file__)

    mode = input("Run in batch mode? (y/n): ").strip().lower()

    title = "" if args.image else input("Main title (e.g. Audio Description Track): ").strip() or "Isolated Audio Description Track"
    footer = "" if args.image else input("Footer (e.g. Audio Only – Sync with your own copy): ").strip() or "Audio Only – Sync with your own copy"

    if mode == "y":
        input_dir = input("Path to folder of audio files: ").strip()
        output_dir = input("Output folder for videos: ").strip() or "output"
        os.makedirs(output_dir, exist_ok=True)
        process_directory(input_dir, title, footer, output_dir, image=args.image, sample=args.sample)
    else:
        audio = input("Path to a single AD audio file (WAV or MP3): ").strip()
        if not os.path.isfile(audio):
            print("File not found.")
            sys.exit(1)

        subtitle = input("Subtitle (e.g. Earth to Echo (2014)): ").strip() or "Unknown Title"
        output = input("Output filename (e.g. ad_video.mp4): ").strip() or "ad_video.mp4"
        generate_video(audio, title, subtitle, footer, output, image=args.image, sample=args.sample)
