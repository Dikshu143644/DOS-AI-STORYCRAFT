# FFmpeg Integration (`integrations/ffmpeg`)

Wraps FFmpeg via `dos_storycraft.integrations.FFmpegAdapter` (`imageio-ffmpeg` / system `ffmpeg`).

## Supported Operations
- `frames_to_mp4`: Encodes PNG/JPEG sequences to H.264 MP4 (`yuv420p`) and probes the result.
- `probe_media`: Extracts duration, resolution, FPS, codecs, and bitrate to JSON.
- `mux_audio_video`: Combines video and audio tracks with AAC encoding.
- `concat_videos`: Concatenates multiple clips.
- `apply_color_grade`: Applies cinematic color grading LUT-style filters.
