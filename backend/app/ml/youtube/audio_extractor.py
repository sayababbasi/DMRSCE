import subprocess
import shutil
import os
from pathlib import Path
from typing import Optional, List, Dict, Any, Callable
from dataclasses import dataclass
from app.core.config import get_settings
from app.core.utils import get_logger

settings = get_settings()
logger = get_logger()

@dataclass
class AudioQuality:
    sample_rate: int
    channels: int
    bitrate: Optional[int] = None
    duration: Optional[float] = None
    file_size_mb: Optional[float] = None

def _verify_ffmpeg(ffmpeg_path: Optional[str] = None) -> str:
    if ffmpeg_path:
        if Path(ffmpeg_path).exists():
            logger.debug("Using FFmpeg from settings: %s", ffmpeg_path)
            return ffmpeg_path
        else:
            logger.warning("FFmpeg path from settings not found: %s", ffmpeg_path)

    ffmpeg_in_path = shutil.which("ffmpeg")
    if ffmpeg_in_path:
        logger.info("Found FFmpeg in PATH: %s", ffmpeg_in_path)
        return ffmpeg_in_path

    default_path = Path("C:\\ffmpeg\\bin\\ffmpeg.exe")
    if default_path.exists():
        logger.info("Found FFmpeg at default path: %s", default_path)
        return str(default_path)

    logger.error("FFmpeg not found anywhere")
    raise RuntimeError(
        "FFmpeg not found. Please install it and add to PATH, "
        "or set FFMPEG_PATH in environment variables."
    )

def _verify_ffmpeg_version(ffmpeg_path: str) -> None:
    try:
        result = subprocess.run(
            [ffmpeg_path, "-version"],
            capture_output=True,
            text=True,
            check=True,
            timeout=10
        )
        version = result.stdout.split('\n')[0]
        logger.info("FFmpeg version: %s", version)
    except Exception:
        logger.debug("Couldn't get FFmpeg version")

def get_audio_info(input_file: Path) -> AudioQuality:
    ffmpeg_path = _verify_ffmpeg(settings.ffmpeg_path)
    # pyrefly: ignore [unnecessary-type-conversion]
    ffprobe_path = str(ffmpeg_path).replace("ffmpeg", "ffprobe")

    if not Path(ffprobe_path).exists():
        ffprobe_path = shutil.which("ffprobe") or ffprobe_path

    try:
        cmd = [
            ffprobe_path,
            "-v", "error",
            "-show_entries", "stream=sample_rate,channels,bit_rate,duration:format=bit_rate",
            "-of", "json",
            str(input_file)
        ]

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True,
            timeout=30
        )

        import json
        data = json.loads(result.stdout)
        
        sample_rate = 0
        channels = 0
        bitrate = None
        duration = None
        
        if "streams" in data and len(data["streams"]) > 0:
            stream = data["streams"][0]
            sample_rate = int(stream.get("sample_rate", 0)) if stream.get("sample_rate") else 0
            channels = int(stream.get("channels", 0)) if stream.get("channels") else 0
            bitrate_str = stream.get("bit_rate")
            if bitrate_str:
                try:
                    bitrate = int(bitrate_str)
                except (ValueError, TypeError):
                    pass
            duration_str = stream.get("duration")
            if duration_str:
                try:
                    duration = float(duration_str)
                except (ValueError, TypeError):
                    pass
        
        if not bitrate and "format" in data:
            format_bitrate = data["format"].get("bit_rate")
            if format_bitrate:
                try:
                    bitrate = int(format_bitrate)
                except (ValueError, TypeError):
                    pass
        
        if not bitrate and sample_rate and channels:
            bitrate = sample_rate * channels * 16

        file_size_mb = input_file.stat().st_size / (1024 * 1024) if input_file.exists() else None

        return AudioQuality(
            sample_rate=sample_rate,
            channels=channels,
            bitrate=bitrate,
            duration=duration,
            file_size_mb=file_size_mb
        )
    except Exception as e:
        logger.warning("Could not get audio info: %s", str(e))
        file_size_mb = input_file.stat().st_size / (1024 * 1024) if input_file.exists() else None
        return AudioQuality(
            sample_rate=0,
            channels=0,
            file_size_mb=file_size_mb
        )

def check_audio_quality(input_file: Path, min_sample_rate: int = 16000) -> Dict[str, Any]:
    info = get_audio_info(input_file)

    quality_report = {
        "file": str(input_file),
        "sample_rate": info.sample_rate,
        "channels": info.channels,
        "bitrate": info.bitrate,
        "duration": info.duration,
        "file_size_mb": info.file_size_mb,
        "is_valid": True,
        "warnings": [],
        "errors": []
    }

    if info.sample_rate < min_sample_rate:
        quality_report["warnings"].append(
            f"Sample rate ({info.sample_rate} Hz) is below recommended ({min_sample_rate} Hz)"
        )

    if not input_file.exists():
        quality_report["errors"].append("File does not exist")
        quality_report["is_valid"] = False

    if info.file_size_mb and info.file_size_mb < 0.001:
        quality_report["warnings"].append("File size is very small (< 1 KB)")

    if info.channels > 2:
        quality_report["warnings"].append(f"Audio has {info.channels} channels (mono/stereo recommended)")

    if quality_report["errors"]:
        quality_report["is_valid"] = False

    return quality_report

def extract_wav(
    input_file: Path,
    output_file: Path,
    sample_rate: int = 16000,
    channels: int = 1,
    normalize: bool = False,
    progress_callback: Optional[Callable[[float], None]] = None
) -> Path:
    logger.info("Converting audio: %s -> %s", input_file.name, output_file.name)

    if not input_file.exists():
        logger.error("Input file not found: %s", input_file)
        raise FileNotFoundError(f"Input file not found: {input_file}")

    quality_report = check_audio_quality(input_file)
    if not quality_report["is_valid"]:
        logger.warning("Audio quality issues detected: %s", quality_report["errors"])

    try:
        ffmpeg_path = _verify_ffmpeg(settings.ffmpeg_path)
        _verify_ffmpeg_version(ffmpeg_path)
    except RuntimeError as e:
        logger.error("FFmpeg not found")
        raise

    try:
        output_file.parent.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        logger.error("Couldn't create output directory: %s", output_file.parent)
        raise RuntimeError(f"Failed to create output directory: {str(e)}") from e

    command = [
        ffmpeg_path,
        "-y",
        "-i", str(input_file),
        "-ac", str(channels),
        "-ar", str(sample_rate),
        "-acodec", "pcm_s16le",
    ]

    if normalize:
        command.extend([
            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11"
        ])

    command.extend([
        "-loglevel", "error",
        str(output_file),
    ])

    logger.info("Running FFmpeg conversion...")
    if normalize:
        logger.info("Audio normalization enabled")

    try:
        result = subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True,
            timeout=600
        )

        if progress_callback:
            progress_callback(1.0)

        if not output_file.exists():
            logger.error("FFmpeg finished but output file not found")
            raise RuntimeError(f"Output file not found: {output_file}")

        output_size = output_file.stat().st_size / (1024 * 1024)
        logger.info("Conversion complete: %s (%.2f MB)", output_file.name, output_size)

        output_quality = check_audio_quality(output_file, min_sample_rate=sample_rate)
        if output_quality["warnings"]:
            logger.warning("Output quality warnings: %s", output_quality["warnings"])

        return output_file

    except subprocess.TimeoutExpired:
        logger.error("FFmpeg conversion timed out (took more than 10 minutes)")
        raise RuntimeError("Conversion timed out") from None
    except subprocess.CalledProcessError as e:
        error = e.stderr if e.stderr else str(e)
        logger.error("FFmpeg conversion failed: %s", error)
        raise RuntimeError(f"Conversion failed: {error}") from e
    except Exception as e:
        logger.exception("Unexpected error during conversion")
        raise RuntimeError(f"Unexpected error: {str(e)}") from e

def extract_wav_batch(
    input_files: List[Path],
    output_dir: Path,
    sample_rate: int = 16000,
    channels: int = 1,
    normalize: bool = False,
    progress_callback: Optional[Callable[[int, int], None]] = None
) -> List[Path]:
    logger.info("Starting batch conversion: %d files", len(input_files))

    output_dir.mkdir(parents=True, exist_ok=True)
    output_files = []

    for idx, input_file in enumerate(input_files, 1):
        try:
            logger.info("Processing file %d/%d: %s", idx, len(input_files), input_file.name)

            output_file = output_dir / (input_file.stem + ".wav")

            def file_progress(progress: float):
                if progress_callback:
                    overall_progress = ((idx - 1) + progress) / len(input_files)
                    progress_callback(int(overall_progress * len(input_files)), len(input_files))

            extracted = extract_wav(
                input_file=input_file,
                output_file=output_file,
                sample_rate=sample_rate,
                channels=channels,
                normalize=normalize,
                progress_callback=file_progress
            )

            output_files.append(extracted)

            if progress_callback:
                progress_callback(idx, len(input_files))

        except Exception as e:
            logger.error("Failed to process file %s: %s", input_file.name, str(e))
            continue

    logger.info("Batch conversion complete: %d/%d files processed",
                len(output_files), len(input_files))

    return output_files

def get_supported_formats() -> List[str]:
    return ['.mp4', '.webm', '.m4a', '.mp3', '.wav', '.ogg', '.flac', '.aac']
