"""Media compression, manifest provenance, and Plane-3 Google Drive offload."""

from .video_pipeline import (
    DEFAULT_EXCLUDES,
    DEFAULT_GDRIVE_ROOT,
    VideoJob,
    build_ffmpeg_cmd,
    build_rclone_check_cmd,
    build_rclone_copy_cmd,
    choose_default_codec,
    write_manifest,
)

__all__ = [
    "DEFAULT_EXCLUDES",
    "DEFAULT_GDRIVE_ROOT",
    "VideoJob",
    "build_ffmpeg_cmd",
    "build_rclone_check_cmd",
    "build_rclone_copy_cmd",
    "choose_default_codec",
    "write_manifest",
]
