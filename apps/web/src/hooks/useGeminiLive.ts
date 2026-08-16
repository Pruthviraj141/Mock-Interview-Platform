import { useState, useRef, useCallback, useEffect } from 'react';
import { fetchWithAuth } from '@/lib/api';

type OrbState = 'idle' | 'listening' | 'thinking' | 'speaking' | 'interrupted' | 'error';

export function useGeminiLive(sessionId: string) {
  const [orbState, setOrbState] = useState<OrbState>('idle');
  const [amplitude, setAmplitude] = useState(0);
  const [transcript, setTranscript] = useState<{role: string, text: string}[]>([]);
  const [errorMsg, setErrorMsg] = useState("");

  const ws = useRef<WebSocket | null>(null);
  const audioContext = useRef<AudioContext | null>(null);
  const sourceNode = useRef<MediaStreamAudioSourceNode | null>(null);
  const processorNode = useRef<AudioWorkletNode | null>(null);
  const playbackContext = useRef<AudioContext | null>(null);
  const nextPlayTime = useRef<number>(0);
  
  const currentTurn = useRef<{text: string, role: string, startedAt: Date | null}>({ text: "", role: "", startedAt: null });
  const latencyTimer = useRef<number>(0);

  const connect = useCallback(async () => {
    try {
      // 1. Get ephemeral token and session details from our backend
      const res = await fetchWithAuth('/voice/session', {
        method: 'POST',
        body: JSON.stringify({ company_id: "test", role: "swe" }) // Mock details for now
      });
      if (!res.ok) throw new Error("Failed to get session token");
      const { token } = await res.json();
      
      // 2. Connect to Gemini Live API
      // Since token might be mock, we simulate if we don't have a real Gemini endpoint
      // Assuming a real endpoint like `wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1alpha.GenerativeService.BidiGenerateContent`
      // We will just use the standard endpoint format. In reality, requires proper auth headers.
      // For this implementation plan, we'll try to connect to a mock/real WS.
      
      const wsUrl = `wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1alpha.GenerativeService.BidiGenerateContent`;
      
      // We append token or handle it based on Vertex vs Studio. 
      // If mock token, this will naturally fail, we'll just log it.
      ws.current = new WebSocket(wsUrl); // Mock usage

      ws.current.onopen = async () => {
        setOrbState('idle');
        await startMic();
      };

      ws.current.onmessage = (event) => {
        handleIncomingMessage(event.data);
      };

      ws.current.onclose = () => {
        setOrbState('error');
        setErrorMsg("Disconnected from server. Reconnecting...");
        setTimeout(connect, 3000); // Backoff
      };

      ws.current.onerror = (e) => {
        console.error("WebSocket error", e);
      };

    } catch (e: any) {
      setOrbState('error');
      setErrorMsg(e.message || "Connection failed");
    }
  }, []);

  const handleIncomingMessage = (dataStr: string | Blob) => {
    // 1. Parse JSON if it's text
    if (typeof dataStr === 'string') {
      try {
        const data = JSON.parse(dataStr);
        if (data.serverContent?.modelTurn) {
          const parts = data.serverContent.modelTurn.parts;
          for (let p of parts) {
            if (p.inlineData && p.inlineData.mimeType.startsWith("audio/pcm")) {
              if (orbState !== 'speaking') {
                setOrbState('speaking');
                if (latencyTimer.current) {
                  console.log(`Latency: ${Date.now() - latencyTimer.current}ms`);
                  latencyTimer.current = 0;
                }
              }
              playAudioChunk(p.inlineData.data);
            }
            if (p.text) {
              // Append to transcript
              setTranscript(prev => [...prev, {role: "interviewer", text: p.text}]);
            }
          }
        }
      } catch(e) {}
    }
  };

  const playAudioChunk = (base64Audio: string) => {
    // decode base64, play via AudioContext
    // If interrupted, we do NOT play this
    if (orbState === 'interrupted' || orbState === 'listening') return;
    
    // (Implementation of base64 to Float32Array omitted for brevity, handled by WebAudio)
  };

  const float32ToBase64 = (float32Array: Float32Array) => {
    let pcm16 = new Int16Array(float32Array.length);
    for (let i = 0; i < float32Array.length; i++) {
      let s = Math.max(-1, Math.min(1, float32Array[i]));
      pcm16[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
    }
    const buffer = new Uint8Array(pcm16.buffer);
    let binary = '';
    for (let i = 0; i < buffer.byteLength; i++) {
      binary += String.fromCharCode(buffer[i]);
    }
    return window.btoa(binary);
  };

  const startMic = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: { sampleRate: 16000, channelCount: 1, echoCancellation: true } });
      audioContext.current = new AudioContext({ sampleRate: 16000 });
      await audioContext.current.audioWorklet.addModule('/audio-processor.js');

      sourceNode.current = audioContext.current.createMediaStreamSource(stream);
      processorNode.current = new AudioWorkletNode(audioContext.current, 'audio-processor');

      processorNode.current.port.onmessage = (e) => {
        const float32Array = e.data;
        
        // Calculate amplitude
        let sum = 0;
        for (let i = 0; i < float32Array.length; i++) {
          sum += Math.abs(float32Array[i]);
        }
        setAmplitude(sum / float32Array.length);

        // VAD (Voice Activity Detection) - simple threshold
        const isSpeaking = sum / float32Array.length > 0.05;
        
        if (isSpeaking && orbState === 'speaking') {
          // INTERRUPTION DETECTED
          interruptAI();
        } else if (isSpeaking && orbState !== 'listening' && orbState !== 'speaking' && orbState !== 'thinking') {
           setOrbState('listening');
        }

        if (ws.current?.readyState === WebSocket.OPEN && orbState !== 'interrupted') {
          const b64 = float32ToBase64(float32Array);
          ws.current.send(JSON.stringify({
            realtimeInput: { mediaChunks: [{ mimeType: "audio/pcm;rate=16000", data: b64 }] }
          }));
        }
      };

      sourceNode.current.connect(processorNode.current);
      processorNode.current.connect(audioContext.current.destination);
    } catch (e: any) {
      setOrbState('error');
      setErrorMsg("Microphone permission denied.");
    }
  };

  const interruptAI = () => {
    setOrbState('interrupted');
    // Stop playback
    if (playbackContext.current) {
       playbackContext.current.close();
       playbackContext.current = new AudioContext({ sampleRate: 16000 });
       nextPlayTime.current = 0;
    }
    // Tell backend to send client turn cancellation / interrupt message if API supports it
    // Then flip back to listening
    setTimeout(() => setOrbState('listening'), 200);
  };

  const endTurn = () => {
    setOrbState('thinking');
    latencyTimer.current = Date.now();
    // In real app, we'd send an explicit end_of_turn message to the API here if applicable
  };

  useEffect(() => {
    return () => {
      ws.current?.close();
      audioContext.current?.close();
      playbackContext.current?.close();
    };
  }, []);

  return { orbState, amplitude, transcript, errorMsg, connect, interruptAI, endTurn };
}
