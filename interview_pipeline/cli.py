"""
Command-line interface for interview-pipeline.

Usage:
    interview-pipeline process video.mkv --company 巢匠 --role ROS开发 --date 2026-06-18
    interview-pipeline extract video.mkv
    interview-pipeline transcribe audio.wav [--model medium] [--device auto]
    interview-pipeline config
"""

import sys
import argparse
from pathlib import Path


def cmd_process(args):
    """Full pipeline: extract → transcribe → analyze → save."""
    from .extractor import extract_audio, get_audio_duration
    from .transcriber import transcribe
    from .analyzer import analyze_with_llm, analyze_transcript_only
    from .obsidian import write_interview_note, archive_transcripts, archive_audio, get_vault_path
    from .config import load_config

    config = load_config(args.config)

    print("=" * 60)
    print(f"Interview Pipeline — {args.company} · {args.role} · {args.date}")
    print("=" * 60)

    # Step 1: Extract audio
    print("\n[1/4] Extracting audio...")
    audio_path = extract_audio(args.video)
    duration = get_audio_duration(str(audio_path))
    print(f"      Duration: {duration:.0f}s ({duration/60:.1f}min)")

    # Step 2: Transcribe
    print("\n[2/4] Transcribing...")
    model_size = args.model or config.whisper.model
    device = args.device if args.device != "auto" else config.whisper.device

    result = transcribe(
        str(audio_path),
        output_dir=str(audio_path.parent),
        model_size=model_size,
        device=device,
        language=config.whisper.language,
        beam_size=config.whisper.beam_size,
    )

    # Build transcript text
    transcript = ""
    for seg in result["segments"]:
        transcript += seg["text"] + "\n"

    # Step 3: Analyze
    print("\n[3/4] Analyzing...")
    if config.llm.api_key:
        print(f"      Using {config.llm.provider} / {config.llm.model}")
        analysis = analyze_with_llm(transcript, config.llm)
    else:
        print("      No LLM API key configured — generating template")
        analysis = analyze_transcript_only(
            transcript,
            company=args.company,
            role=args.role,
            date=args.date,
            model_info=result["metadata"],
        )

    # Step 4: Save to Obsidian
    print("\n[4/4] Saving to Obsidian...")
    vault = str(get_vault_path(config.obsidian.vault_path))
    output_dir = config.obsidian.output_dir or ""

    if config.output.save_audio:
        archive_audio(str(audio_path), args.company, args.date, vault, output_dir)

    if config.output.save_transcript_json or config.output.save_transcript_txt:
        archive_transcripts(
            result["json_path"],
            result["txt_path"],
            result.get("meta_path"),
            args.company,
            args.date,
            vault,
            output_dir,
        )

    note_path = write_interview_note(analysis, args.company, args.role, args.date, vault, output_dir)

    print(f"\n{'=' * 60}")
    print("Pipeline complete!")
    print(f"  Note: {note_path}")
    print(f"  Vault: {vault}")
    print(f"{'=' * 60}")


def cmd_extract(args):
    """Extract audio only."""
    from .extractor import extract_audio, get_audio_duration

    audio_path = extract_audio(args.video, args.output)
    duration = get_audio_duration(str(audio_path))
    print(f"Duration: {duration:.0f}s ({duration/60:.1f}min)")
    print(f"Output: {audio_path}")


def cmd_transcribe(args):
    """Transcribe audio only."""
    from .transcriber import transcribe
    from .config import load_config

    config = load_config(args.config)
    model_size = args.model or config.whisper.model
    device = args.device if args.device != "auto" else config.whisper.device

    result = transcribe(
        args.audio,
        output_dir=args.output_dir,
        model_size=model_size,
        device=device,
        language=config.whisper.language,
        beam_size=config.whisper.beam_size,
    )

    print(f"\nOutput files:")
    print(f"  JSON: {result['json_path']}")
    print(f"  TXT:  {result['txt_path']}")
    print(f"  Meta: {result['meta_path']}")


def cmd_config(args):
    """Manage configuration."""
    from .config import save_default_config, load_config

    if args.init:
        path = save_default_config()
        print(f"Config created: {path}")
        print("Edit this file to set your LLM API key and Obsidian vault path.")
    else:
        config = load_config()
        print(f"Whisper model: {config.whisper.model}")
        print(f"Whisper device: {config.whisper.device}")
        print(f"LLM provider: {config.llm.provider}")
        print(f"LLM model: {config.llm.model}")
        print(f"LLM API key: {'✓ set' if config.llm.api_key else '✗ not set'}")
        print(f"Obsidian vault: {config.obsidian.vault_path or 'auto-detect'}")
        print(f"Output dir: {config.obsidian.output_dir or '(vault root)'}")


def cmd_watch(args):
    """Watch a directory for new video files."""
    import time
    from pathlib import Path

    watch_dir = Path(args.directory)
    if not watch_dir.exists():
        print(f"Error: directory not found: {watch_dir}")
        sys.exit(1)

    print(f"Watching {watch_dir} for new videos...")
    print("(Press Ctrl+C to stop)")

    known_files = set(str(p) for p in watch_dir.glob("*"))
    video_extensions = {".mkv", ".mp4", ".avi", ".mov", ".webm", ".flv"}

    try:
        while True:
            current_files = set(str(p) for p in watch_dir.glob("*"))
            new_files = current_files - known_files

            for f in sorted(new_files):
                p = Path(f)
                if p.suffix.lower() in video_extensions and p.stat().st_size > 0:
                    print(f"\nNew video detected: {p.name}")
                    # Run process with defaults
                    # In watch mode, we use filename convention: Company-Role-Date.mkv
                    try:
                        name_parts = p.stem.split("-")
                        company = name_parts[0] if len(name_parts) > 0 else "Unknown"
                        role = name_parts[1] if len(name_parts) > 1 else "Unknown"
                        date = name_parts[2] if len(name_parts) > 2 else time.strftime("%Y-%m-%d")
                    except (IndexError, ValueError):
                        company = p.stem
                        role = "Unknown"
                        date = time.strftime("%Y-%m-%d")

                    # Create a mock args and run process
                    mock_args = argparse.Namespace(
                        video=str(p),
                        company=company,
                        role=role,
                        date=date,
                        model=None,
                        device="auto",
                        config=None,
                    )
                    cmd_process(mock_args)

            known_files = current_files
            time.sleep(5)

    except KeyboardInterrupt:
        print("\nWatch stopped.")


def main():
    parser = argparse.ArgumentParser(
        description="Interview Pipeline — OBS recording → transcription → AI analysis → Obsidian",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  interview-pipeline process video.mkv -c 巢匠 -r ROS开发 -d 2026-06-18
  interview-pipeline extract video.mkv
  interview-pipeline transcribe audio.wav --model medium
  interview-pipeline config --init
  interview-pipeline watch ~/Videos/OBS/
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # process
    p_process = subparsers.add_parser("process", help="Run full pipeline")
    p_process.add_argument("video", help="Path to interview video")
    p_process.add_argument("-c", "--company", required=True, help="Company short name")
    p_process.add_argument("-r", "--role", required=True, help="Position title")
    p_process.add_argument("-d", "--date", required=True, help="Interview date (YYYY-MM-DD)")
    p_process.add_argument("-m", "--model", help="Whisper model (default: from config)")
    p_process.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"])
    p_process.add_argument("--config", help="Path to config file")

    # extract
    p_extract = subparsers.add_parser("extract", help="Extract audio from video")
    p_extract.add_argument("video", help="Path to video file")
    p_extract.add_argument("-o", "--output", help="Output WAV path")

    # transcribe
    p_transcribe = subparsers.add_parser("transcribe", help="Transcribe audio to text")
    p_transcribe.add_argument("audio", help="Path to audio file (16kHz mono WAV)")
    p_transcribe.add_argument("-m", "--model", help="Whisper model")
    p_transcribe.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"])
    p_transcribe.add_argument("-o", "--output-dir", help="Output directory")
    p_transcribe.add_argument("--config", help="Path to config file")

    # config
    p_config = subparsers.add_parser("config", help="Manage configuration")
    p_config.add_argument("--init", action="store_true", help="Create default config file")

    # watch
    p_watch = subparsers.add_parser("watch", help="Watch directory for new recordings")
    p_watch.add_argument("directory", help="Directory to watch (e.g., OBS output folder)")

    args = parser.parse_args()

    if args.command == "process":
        cmd_process(args)
    elif args.command == "extract":
        cmd_extract(args)
    elif args.command == "transcribe":
        cmd_transcribe(args)
    elif args.command == "config":
        cmd_config(args)
    elif args.command == "watch":
        cmd_watch(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
