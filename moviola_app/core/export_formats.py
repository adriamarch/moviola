"""Resolucions, codecs, qualitats i valors predefinits d'exportació."""
from __future__ import annotations


RES = {"1080p Full HD": (1920, 1080), "4K UHD": (3840, 2160), "1440p": (2560, 1440), "720p HD": (1280, 720),
       "Vertical 1080×1920": (1080, 1920), "Quadrat 1080×1080": (1080, 1080)}


FPS = ["24", "25", "30", "50", "60"]


AAC = ["-c:a", "aac", "-b:a", "320k"]


CODECS = {
    "H.264 (MP4)": (["-c:v", "libx264", "-preset", "slow", "-crf", "{q}", "-pix_fmt", "yuv420p", "-movflags", "+faststart"], ".mp4", AAC),
    "H.265 / HEVC (MP4)": (["-c:v", "libx265", "-preset", "medium", "-crf", "{q}", "-pix_fmt", "yuv420p", "-tag:v", "hvc1"], ".mp4", AAC),
    "ProRes 422 HQ (MOV)": (["-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le"], ".mov", ["-c:a", "pcm_s16le"]),
    "VP9 (WEBM)": (["-c:v", "libvpx-vp9", "-crf", "{q}", "-b:v", "0", "-row-mt", "1"], ".webm", ["-c:a", "libopus", "-b:a", "256k"]),
    "Només àudio (WAV 24 bit)": (None, ".wav", ["-c:a", "pcm_s24le"]),
    "Només àudio (MP3 320k)": (None, ".mp3", ["-c:a", "libmp3lame", "-b:a", "320k"]),
}


QUAL = {"Màxima": 14, "Alta": 18, "Mitjana": 23, "Petita": 28}


# Valors predefinits d'exportació: (resolució, codec, qualitat, normalitzar volum)
PRESETS = {
    "Personalitzat": None,
    "YouTube 1080p": ("1080p Full HD", "H.264 (MP4)", "Alta", True),
    "YouTube 4K": ("4K UHD", "H.265 / HEVC (MP4)", "Alta", True),
    "Vertical (Reels / TikTok / Shorts)": ("Vertical 1080×1920", "H.264 (MP4)", "Alta", True),
    "Màster ProRes": ("1080p Full HD", "ProRes 422 HQ (MOV)", "Màxima", False),
    "Quadrat (Instagram)": ("Quadrat 1080×1080", "H.264 (MP4)", "Alta", True),
    "Només àudio (WAV)": ("1080p Full HD", "Només àudio (WAV 24 bit)", "Màxima", False),
    "Podcast (MP3)": ("1080p Full HD", "Només àudio (MP3 320k)", "Màxima", True),
}
