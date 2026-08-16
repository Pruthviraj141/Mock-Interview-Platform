# Voice Rules

## Latency
- **Latency Budget:** First-audio-token response must be under ~800ms after the student stops speaking.
- **Audio Chunking:** Use 20–40ms audio chunks to ensure smooth streaming.

## Interruption Handling
- **Immediate Discard:** Upon detecting a user interruption, any buffered output audio must be discarded immediately.
- **State Switch:** The system must gracefully switch states to `listening` without trailing audio artifacts.

## Interface
- **VoiceProvider:** All Voice interactions (Gemini Live WebSocket, etc.) must implement a unified `VoiceProvider` interface to ensure the provider can be swapped at any time.
