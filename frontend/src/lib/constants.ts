/**
 * AI-MedAssist — Application Constants
 */

export const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:5000";

export const WS_URL =
  process.env.NEXT_PUBLIC_WS_URL || "http://localhost:5000";

export const ROUTES = {
  HOME: "/",
  LOGIN: "/login",
  REGISTER: "/register",
  CHAT: "/chat",
  HISTORY: "/history",
} as const;

export const API_ENDPOINTS = {
  AUTH: {
    REGISTER: "/api/auth/register",
    LOGIN: "/api/auth/login",
    LOGOUT: "/api/auth/logout",
    REFRESH: "/api/auth/refresh",
    ME: "/api/auth/me",
  },
  SESSIONS: {
    LIST: "/api/sessions",
    CREATE: "/api/sessions",
    GET: (id: string) => `/api/sessions/${id}`,
    DELETE: (id: string) => `/api/sessions/${id}`,
    MESSAGES: (id: string) => `/api/sessions/${id}/messages`,
  },
  CHAT: {
    STREAM: "/api/chat/stream",
  },
} as const;

export const WS_EVENTS = {
  CONNECT: "connect",
  DISCONNECT: "disconnect",
  AUDIO_CHUNK: "audio_chunk",
  START_RECORDING: "start_recording",
  STOP_RECORDING: "stop_recording",
  TRANSCRIPT_PARTIAL: "transcript_partial",
  TRANSCRIPT_FINAL: "transcript_final",
  RECORDING_STARTED: "recording_started",
  RECORDING_STOPPED: "recording_stopped",
  ERROR: "error",
  CONNECTED: "connected",
} as const;

export const SSE_EVENTS = {
  TOKEN: "token",
  METADATA: "metadata",
  DONE: "done",
  EMERGENCY: "emergency",
  ERROR: "error",
} as const;
