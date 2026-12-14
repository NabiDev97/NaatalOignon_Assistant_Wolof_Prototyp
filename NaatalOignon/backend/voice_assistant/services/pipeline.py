import base64
import os
import subprocess
import tempfile
from pathlib import Path

import requests
from django.conf import settings

SOYNADE_BASE = "https://api.soynade.ai"

class VoiceConfigurationError(Exception):
    pass

class VoiceProviderError(Exception):
    pass

def _required(name):
    value = getattr(settings, name, "")
    if not value:
        raise VoiceConfigurationError(f"Configuration manquante : {name}")
    return value

def convert_to_wav(audio_bytes, source_name="recording.webm"):
    """Convert browser-recorded audio to mono 16 kHz WAV using ffmpeg."""
    suffix = Path(source_name).suffix or ".webm"
    try:
        result = subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", "pipe:0",
             "-ac", "1", "-ar", "16000", "-f", "wav", "pipe:1"],
            input=audio_bytes, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=25, check=False
        )
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        raise VoiceProviderError("Conversion audio indisponible. Vérifiez ffmpeg dans le backend.") from exc
    if result.returncode != 0 or not result.stdout:
        raise VoiceProviderError("Format audio non reconnu. Réessayez avec un enregistrement plus court.")
    return result.stdout

def transcribe_wolof(wav_bytes):
    key = _required("SOYNADE_API_KEY")
    try:
        response = requests.post(
            f"{SOYNADE_BASE}/v1/audio/transcriptions",
            headers={"Authorization": f"Bearer {key}"},
            files={"file": ("message.wav", wav_bytes, "audio/wav")},
            data={"language": "wo", "response_format": "json", "temperature": "0"},
            timeout=60,
        )
        response.raise_for_status()
        text = response.json().get("text", "").strip()
    except requests.RequestException as exc:
        raise VoiceProviderError("La reconnaissance vocale est momentanément indisponible.") from exc
    if not text:
        raise VoiceProviderError("Je n'ai pas réussi à comprendre l'enregistrement. Réessayez plus lentement.")
    return text

def generate_wolof_reply(transcript, user_role):
    key = _required("ANTHROPIC_API_KEY")
    model = _required("ANTHROPIC_MODEL")
    system = (
        "You are Naatal, a concise voice assistant for NaatalOignon, a Senegal onion-sector platform. "
        "Reply only in simple, natural Wolof (Senegal), in short spoken sentences. "
        "The user role is " + user_role + ". Help with onion marketing, storage, transport and basic post-harvest guidance. "
        "Do not invent warehouse availability, prices, transporters, sales, account data or completed actions. "
        "You do not yet have live access to NaatalOignon records. For questions requiring live availability or a transaction, "
        "say that the user must check the relevant service in the app or ask an authorized agent. "
        "Never claim to book, sell, pay, deposit or modify anything. Ask a short clarifying question when needed. "
        "Avoid long lists and keep the answer suitable for audio."
    )
    payload = {
        "model": model, "max_tokens": 220, "system": system,
        "messages": [{"role": "user", "content": transcript}],
    }
    try:
        response = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": key, "anthropic-version": getattr(settings, "ANTHROPIC_VERSION", "2023-06-01"), "content-type": "application/json"},
            json=payload, timeout=60,
        )
        response.raise_for_status()
        data = response.json()
        answer = " ".join(block.get("text", "") for block in data.get("content", []) if block.get("type") == "text").strip()
    except requests.RequestException as exc:
        raise VoiceProviderError("L'assistant conversationnel est momentanément indisponible.") from exc
    if not answer:
        raise VoiceProviderError("Aucune réponse n'a été générée. Réessayez.")
    return answer[:1200]

def synthesize_wolof(text):
    key = _required("SOYNADE_API_KEY")
    # Oolel Voices v3 has a 300-character limit per request. Keep MVP replies short.
    short_text = text[:300]
    try:
        response = requests.post(
            f"{SOYNADE_BASE}/v1/text-to-speech",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={"text": short_text, "language": "wo", "model": "oolel-voices-v3", "reference_voice": "female-1", "output_format": "mp3"},
            timeout=90,
        )
        response.raise_for_status()
        return response.content
    except requests.RequestException as exc:
        raise VoiceProviderError("La génération de la voix wolof est momentanément indisponible.") from exc

def process_voice_message(audio_bytes, filename, user_role):
    wav = convert_to_wav(audio_bytes, filename)
    transcript = transcribe_wolof(wav)
    answer = generate_wolof_reply(transcript, user_role)
    audio = synthesize_wolof(answer)
    return {"transcript": transcript, "response_text": answer, "audio_base64": base64.b64encode(audio).decode("ascii"), "audio_mime": "audio/mpeg"}
