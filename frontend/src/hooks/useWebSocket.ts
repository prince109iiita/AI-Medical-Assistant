"use client";

/**
 * AI-MedAssist — WebSocket Hook
 *
 * Socket.IO client with JWT auth on handshake,
 * exponential backoff reconnection, and heartbeat monitoring.
 */

import { useState, useEffect, useCallback, useRef } from "react";
import { io, Socket } from "socket.io-client";
import { WS_URL, WS_EVENTS } from "@/lib/constants";

interface UseWebSocketReturn {
  isConnected: boolean;
  lastTranscript: string;
  isTranscribing: boolean;
  error: string | null;
  startRecording: (sessionId: string) => void;
  stopRecording: () => void;
  sendAudioChunk: (chunk: ArrayBuffer) => void;
}

export function useWebSocket(token?: string): UseWebSocketReturn {
  const [isConnected, setIsConnected] = useState(false);
  const [lastTranscript, setLastTranscript] = useState("");
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const socketRef = useRef<Socket | null>(null);

  useEffect(() => {
    if (!token) return;

    const socket = io(WS_URL, {
      auth: { token },
      transports: ["websocket"],
      reconnection: true,
      reconnectionAttempts: 10,
      reconnectionDelay: 1000,
      reconnectionDelayMax: 30000,
      timeout: 10000,
    });

    socketRef.current = socket;

    socket.on(WS_EVENTS.CONNECT, () => {
      setIsConnected(true);
      setError(null);
    });

    socket.on(WS_EVENTS.DISCONNECT, (reason) => {
      setIsConnected(false);
      if (reason === "io server disconnect") {
        setError("Server disconnected");
      }
    });

    socket.on(WS_EVENTS.CONNECTED, () => {
      setIsConnected(true);
    });

    socket.on("transcript_partial", (data: { text: string }) => {
      setLastTranscript(data.text);
    });

    socket.on(WS_EVENTS.RECORDING_STOPPED, (data: { transcript: string }) => {
      setLastTranscript(data.transcript);
      setIsTranscribing(false);
    });

    socket.on(WS_EVENTS.ERROR, (data: { message: string }) => {
      setError(data.message);
    });

    socket.on("connect_error", (err) => {
      setError(`Connection error: ${err.message}`);
    });

    return () => {
      socket.disconnect();
      socketRef.current = null;
    };
  }, [token]);

  const startRecording = useCallback((sessionId: string) => {
    if (socketRef.current) {
      socketRef.current.emit(WS_EVENTS.START_RECORDING, {
        session_id: sessionId,
      });
      setIsTranscribing(true);
      setLastTranscript("");
    }
  }, []);

  const stopRecording = useCallback(() => {
    if (socketRef.current) {
      socketRef.current.emit(WS_EVENTS.STOP_RECORDING);
    }
  }, []);

  const sendAudioChunk = useCallback((chunk: ArrayBuffer) => {
    if (socketRef.current && socketRef.current.connected) {
      socketRef.current.emit(WS_EVENTS.AUDIO_CHUNK, chunk);
    }
  }, []);

  return {
    isConnected,
    lastTranscript,
    isTranscribing,
    error,
    startRecording,
    stopRecording,
    sendAudioChunk,
  };
}
