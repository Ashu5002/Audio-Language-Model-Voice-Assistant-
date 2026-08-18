# ALM Project Knowledge Base

ALM stands for Audio Language Model. It is a Python and Streamlit based voice
assistant that understands both user speech and non-speech background audio.

The app records microphone audio with sounddevice, detects speech boundaries
using RMS energy and silence thresholds, transcribes speech with Groq Whisper,
detects acoustic context with Librosa features and TensorFlow Hub YAMNet, then
sends the combined context to a Groq Llama model for a short helpful response.

The main app is built with Streamlit. Streamlit handles the chat screen,
sidebar navigation, microphone button, history page, music page, settings page,
Firebase Google login, and sound monitor.

The audio encoder is in src/encoder.py. It handles Whisper transcription,
YAMNet sound classification, rule-based acoustic detection, and mel spectrogram
feature extraction.

The adapter layer is in src/adapter.py. It converts detected audio information
into a prompt-friendly context for the language model.

The action layer is in src/actions.py and src/music_module.py. It supports
music playback, stop music, Google search, calculator, timers, and emergency
alerts.

RAG means Retrieval Augmented Generation. In ALM, RAG retrieves relevant local
knowledge snippets from data/rag_docs before the LLM answers. This helps the
assistant answer project-specific or domain-specific questions more accurately.

MCP means Model Context Protocol. In this project, the MCP-style workflow
organizes the assistant process into clear context/tool steps: input capture,
audio encoding, language resolution, RAG retrieval, LLM response generation,
and action execution.
