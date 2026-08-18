"""
adapter.py - The Bridge (Adapter Layer)
========================================
Translates Mel-spectrogram embeddings into a textual context summary
that can be understood by the LLM (Llama 3 via Groq).

Architecture:
  Mel Embedding (128 × T)
       ↓  Global Average Pooling  →  (128,)
       ↓  Linear(128 → 256)       →  (256,)
       ↓  ReLU
       ↓  Linear(256 → 64)        →  (64,)
       ↓  Serialised to context string for LLM prompt
"""

import numpy as np
from typing import Optional

try:
    import torch
    import torch.nn as nn
except Exception as e:
    torch = None
    nn = None
    print(f"[Adapter] Torch unavailable; learned adapter fallback disabled: {e}")


# ── Model Definition ─────────────────────────────────────────────────────────

if torch is not None:
    class AudioAdapter(nn.Module):
        """
        Lightweight 2-layer MLP that projects Mel features into a
        compact semantic space. Weights are randomly initialised here
        (training pipeline is in train_adapter.py).
        """

        def __init__(self, input_dim: int = 128, hidden_dim: int = 256, output_dim: int = 64):
            super().__init__()
            self.net = nn.Sequential(
                nn.Linear(input_dim, hidden_dim),
                nn.ReLU(),
                nn.Dropout(0.1),
                nn.Linear(hidden_dim, output_dim),
                nn.Tanh(),
            )

        def forward(self, mel_tensor: torch.Tensor) -> torch.Tensor:
            """
            Args:
                mel_tensor: shape (128, T)  — output of encoder.extract_mel_embedding()
            Returns:
                projected:  shape (64,)
            """
            # Global average pooling across time axis -> (128,)
            pooled    = mel_tensor.mean(dim=-1)
            projected = self.net(pooled)
            return projected
else:
    AudioAdapter = None


# ── Singleton instance ────────────────────────────────────────────────────────

_adapter_model: Optional[AudioAdapter] = None


def _get_adapter() -> AudioAdapter:
    if AudioAdapter is None:
        raise RuntimeError("Torch is not installed, so AudioAdapter is unavailable.")
    global _adapter_model
    if _adapter_model is None:
        _adapter_model = AudioAdapter()
        _adapter_model.eval()
        print("[Adapter] AudioAdapter initialised (random weights)")
    return _adapter_model


# ── Public API ────────────────────────────────────────────────────────────────

def build_llm_context(encoder_output: dict) -> str:
    """
    Takes the full encoder output dict and returns a rich context string
    to be injected into the LLM system prompt.

    Args:
        encoder_output: dict from encoder.transcribe_audio()

    Returns:
        context_str: formatted string for LLM prompt injection
    """
    transcript = encoder_output.get("transcript", "")
    language   = encoder_output.get("language", "en")
    acoustic   = encoder_output.get("acoustic", {})
    # Build context from deterministic detector outputs only. The adapter model
    # is random unless a trained checkpoint is loaded, so keep it out of prompts.
    events  = acoustic.get("events",  ["speech_only"])
    context = acoustic.get("context", "normal")

    # Map context to tone instruction
    tone_map = {
        "normal":     "Respond in a helpful and friendly tone.",
        "distressed": "The user may be upset or crying. Respond with extra empathy and care.",
        "emergency":  "EMERGENCY DETECTED. Respond calmly, prioritise safety information.",
        "silent":     "No speech detected. Ask the user if they need help.",
        "noisy":      "The user is in a noisy environment. Keep your response short and clear.",
        "cheerful":   "The user seems cheerful. Match their positive energy.",
    }

    tone_instruction = tone_map.get(context, tone_map["normal"])

    context_str = f"""
[AUDIO CONTEXT]
- Detected language     : {language}
- Acoustic events       : {', '.join(events)}
- Environmental context : {context}
- Tone instruction      : {tone_instruction}
[USER TRANSCRIPT]
{transcript}
""".strip()

    return context_str


def get_acoustic_summary(encoder_output: dict) -> str:
    """Returns a short human-readable summary for the UI."""
    acoustic = encoder_output.get("acoustic", {})
    events   = acoustic.get("events",  ["speech_only"])
    context  = acoustic.get("context", "normal")
    return f"🎧 Context: **{context}** | Events: {', '.join(events)}"
