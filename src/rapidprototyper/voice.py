"""100% local conversational voice pipeline (ASR + TTS + deterministic CAD intent parser).

Zero cloud voice APIs:

- Local ASR: ``faster-whisper`` when installed (graceful text fallback otherwise).
- Local TTS: ``piper`` -> ``kokoro-onnx`` -> macOS ``say`` -> Linux ``espeak-ng``.
- Deterministic Natural-Language CAD Spec Parser: turns spoken instructions such
  as *"Make the SFP clearance 0.35 mm and add 4 M4 clamp tabs"* into exact
  parametric overrides, DFM auto-repair commands, or guarded print requests.
"""

from __future__ import annotations

import importlib.util
import re
import shutil
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class VoiceIntent:
    """Structured action and parametric delta parsed from a spoken/text prompt."""

    utterance: str
    action: str  # update_part | auto_repair | inject_defect | slice | dispatch_request | status
    part: str
    updates: dict[str, Any] = field(default_factory=dict)
    slice_options: dict[str, Any] = field(default_factory=dict)
    requires_confirm: bool = False
    spoken_reply: str = ""
    confidence: float = 0.95

    def to_dict(self) -> dict[str, Any]:
        """Serialize into a compact dictionary."""
        return asdict(self)


def detect_voice_backends() -> dict[str, Any]:
    """Inspect available local offline ASR and TTS backends."""
    asr_backend = "faster-whisper" if importlib.util.find_spec("faster_whisper") else "browser-web-speech / text"
    tts_backend = "browser-speech-synthesis"
    for candidate in ("piper", "espeak-ng", "espeak", "say"):
        if shutil.which(candidate):
            tts_backend = candidate
            break
    if importlib.util.find_spec("kokoro_onnx") is not None and tts_backend in ("say", "espeak-ng", "espeak", "browser-speech-synthesis"):
        tts_backend = "kokoro-onnx"
    return {
        "asr_backend": asr_backend,
        "tts_backend": tts_backend,
        "cloud_voice_apis": 0,
    }


def transcribe_audio(audio_path: str | Path, model_size: str = "base") -> dict[str, Any]:
    """Transcribe a local WAV/MP3 audio clip via ``faster-whisper`` if installed."""
    path = Path(audio_path)
    if not path.is_file():
        return {"status": "error", "text": "", "backend": "none", "detail": f"Audio not found: {path}"}
    if importlib.util.find_spec("faster_whisper") is None:
        return {
            "status": "unavailable",
            "text": "",
            "backend": "text-fallback",
            "detail": "Install faster-whisper (pixi install -e hardware) for local microphone WAV ASR.",
        }
    from faster_whisper import WhisperModel  # type: ignore[import-not-found]

    model = WhisperModel(model_size, compute_type="int8")
    segments, info = model.transcribe(str(path), beam_size=1)
    transcript = " ".join(seg.text.strip() for seg in segments).strip()
    return {
        "status": "ok",
        "text": transcript,
        "language": getattr(info, "language", "en"),
        "backend": f"faster-whisper:{model_size}",
    }


def speak_local(text: str, execute: bool = False) -> dict[str, Any]:
    """Synthesize spoken feedback locally via piper / say / espeak-ng (0 cloud)."""
    info = detect_voice_backends()
    backend = info["tts_backend"]
    if not execute:
        return {"spoken": False, "backend": backend, "text": text}
    try:
        if backend == "say":
            subprocess.Popen(["say", text], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"spoken": True, "backend": "say", "text": text}
        if backend in ("espeak-ng", "espeak"):
            subprocess.Popen([backend, text], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"spoken": True, "backend": backend, "text": text}
    except Exception:
        pass
    return {"spoken": False, "backend": backend, "text": text}


def parse_part_intent(
    utterance: str,
    current_part: str = "datacenter_taskboard",
    current_params: dict[str, Any] | None = None,
) -> VoiceIntent:
    """Deterministically parse natural-language engineering instructions into CAD updates."""
    text = utterance.strip()
    low = text.lower()
    part = current_part
    updates: dict[str, Any] = {}
    slice_opts: dict[str, Any] = {}

    # 1. Part selection
    if any(k in low for k in ("zed", "camera mount", "stereo camera", "camera bracket")):
        part = "zed_camera_mount"
    elif any(k in low for k in ("gripper", "finger", "rebot", "jaw pad")):
        part = "rebot_gripper_finger"
    elif any(k in low for k in ("taskboard", "task board", "optics", "sfp", "sc ", "datacenter")):
        part = "datacenter_taskboard"

    # 2. High-level action detection
    if any(k in low for k in ("repair", "auto-fix", "autofix", "fix dfm", "fix wall", "fix clearance")):
        return VoiceIntent(
            utterance=text,
            action="auto_repair",
            part=part,
            spoken_reply=f"Running deterministic 5-point DFM auto-repair on {part.replace('_', ' ')}.",
        )
    if any(k in low for k in ("inject defect", "broken v1", "thin defect", "fail dfm")):
        return VoiceIntent(
            utterance=text,
            action="inject_defect",
            part=part,
            spoken_reply=f"Generating intentional v1 defect preset for {part.replace('_', ' ')} to demonstrate DFM detection.",
        )

    # 3. Extract explicit numeric engineering parameters
    m_clr = re.search(
        r"(?:clearance|tolerance|gap)\s*(?:to|of|=|:|at)?\s*(\d+(?:\.\d+)?)\s*(?:mm)?",
        low,
    )
    if m_clr:
        updates["clearance_mm"] = round(float(m_clr.group(1)), 3)

    m_wall = re.search(
        r"(?:wall(?:s|\s+thickness)?)\s*(?:to|of|=|:|at)?\s*(\d+(?:\.\d+)?)\s*(?:mm)?",
        low,
    )
    if m_wall:
        updates["wall_mm"] = round(float(m_wall.group(1)), 3)
    elif "thicker wall" in low:
        cur = float((current_params or {}).get("wall_mm", 2.4))
        updates["wall_mm"] = round(min(6.0, cur + 0.8), 2)

    m_sfp = re.search(r"(\d+)\s*(?:x\s*)?sfp", low)
    if m_sfp:
        updates["sfp_bays"] = max(1, min(6, int(m_sfp.group(1))))

    m_sc = re.search(r"(\d+)\s*(?:x\s*)?sc\b", low)
    if m_sc:
        updates["sc_bays"] = max(1, min(6, int(m_sc.group(1))))

    m_tabs = re.search(r"(\d+)\s*(?:m\d+\s*)?(?:clamp\s*)?tab", low)
    if m_tabs:
        updates["clamp_tabs"] = max(2, min(6, int(m_tabs.group(1))))

    m_bolt = re.search(r"\bm([3456])\b", low)
    if m_bolt:
        bolt_map = {"3": 3.4, "4": 4.4, "5": 5.4, "6": 6.4}
        updates["mount_hole_mm"] = bolt_map[m_bolt.group(1)]

    m_hole = re.search(r"(?:mount\s*hole|hole\s*diameter)\s*(?:to|of|=)?\s*(\d+(?:\.\d+)?)", low)
    if m_hole:
        updates["mount_hole_mm"] = round(float(m_hole.group(1)), 2)

    m_tilt = re.search(
        r"(?:tilt|angle)\s*(?:to|of|=|:|at)?\s*(-?\d+(?:\.\d+)?)\s*(?:deg|degree|degrees|°)?",
        low,
    )
    if not m_tilt:
        m_tilt = re.search(r"(-?\d+(?:\.\d+)?)\s*(?:deg|degree|degrees|°)\s*(?:tilt|angle)", low)
    if m_tilt:
        updates["tilt_deg"] = round(float(m_tilt.group(1)), 1)

    m_fillet = re.search(r"(?:fillet|chamfer)\s*(?:to|of|=)?\s*(\d+(?:\.\d+)?)", low)
    if m_fillet:
        updates["fillet_mm"] = round(float(m_fillet.group(1)), 2)

    m_teeth = re.search(r"(\d+)\s*(?:grip\s*)?teeth", low)
    if m_teeth:
        updates["grip_teeth"] = max(3, min(14, int(m_teeth.group(1))))

    for dim_word, key in (("length", "length_mm"), ("width", "width_mm"), ("height", "height_mm")):
        m_dim = re.search(rf"{dim_word}\s*(?:to|of|=)?\s*(\d+(?:\.\d+)?)\s*(?:mm)?", low)
        if m_dim:
            updates[key] = round(float(m_dim.group(1)), 1)

    # 4. Slicing & guarded print dispatch intents
    for mat in ("PETG", "ABS", "PLA"):
        if re.search(rf"\b{mat.lower()}\b", low):
            slice_opts["material"] = mat
            break
    m_layer = re.search(r"(\d+\.\d+)\s*mm\s*layer", low)
    if m_layer:
        slice_opts["layer_height_mm"] = float(m_layer.group(1))
    m_infill = re.search(r"(\d+)\s*%\s*infill", low)
    if m_infill:
        slice_opts["infill_ratio"] = round(int(m_infill.group(1)) / 100.0, 2)

    if any(k in low for k in ("print it", "send to bambu", "send to printer", "dispatch", "start print")) and not updates:
        return VoiceIntent(
            utterance=text,
            action="dispatch_request",
            part=part,
            slice_options=slice_opts,
            requires_confirm=True,
            spoken_reply=(
                f"Print job for {part.replace('_', ' ')} is staged for Bambu Lab P2S. "
                "Please tap Confirm Print or pass --confirm to release the safety gate."
            ),
        )

    if "slice" in low and not updates:
        return VoiceIntent(
            utterance=text,
            action="slice",
            part=part,
            slice_options=slice_opts,
            spoken_reply=f"Slicing {part.replace('_', ' ')} locally for Bambu Lab P2S.",
        )

    if updates:
        delta_desc = ", ".join(f"{k.replace('_', ' ')} to {v}" for k, v in updates.items())
        reply = f"Updated {part.replace('_', ' ')}: set {delta_desc}. Rebuilding watertight STL and running 5-point DFM check."
    else:
        reply = f"Loaded {part.replace('_', ' ')} and ran watertight CAD build plus 5-point DFM inspection."

    return VoiceIntent(
        utterance=text,
        action="update_part",
        part=part,
        updates=updates,
        slice_options=slice_opts,
        spoken_reply=reply,
    )
