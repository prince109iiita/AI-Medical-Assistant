/**
 * AI-MedAssist — Socket.IO Client Configuration
 */

import { io, Socket } from "socket.io-client";
import { WS_URL } from "./constants";

let socket: Socket | null = null;

export function getSocket(token?: string): Socket {
  if (socket && socket.connected) {
    return socket;
  }

  socket = io(WS_URL, {
    auth: { token },
    transports: ["websocket"],
    reconnection: true,
    reconnectionAttempts: 10,
    reconnectionDelay: 1000,
    reconnectionDelayMax: 30000,
    timeout: 10000,
  });

  return socket;
}

export function disconnectSocket(): void {
  if (socket) {
    socket.disconnect();
    socket = null;
  }
}

export { socket };
