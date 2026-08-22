"use client";

/**
 * AI-MedAssist — Main Chat Page
 *
 * Full chat interface with sidebar, message history, text input,
 * audio recorder, and SSE streaming responses.
 */

import React, { useState, useEffect, useRef, useCallback } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/context/AuthContext";
import { useSSE } from "@/hooks/useSSE";
import { api } from "@/lib/api";
import { API_ENDPOINTS } from "@/lib/constants";
import Sidebar from "@/components/layout/Sidebar";
import MessageBubble from "@/components/chat/MessageBubble";
import AudioRecorder from "@/components/chat/AudioRecorder";
import EmergencyBanner from "@/components/chat/EmergencyBanner";
import styles from "./chat.module.css";

interface Message {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  is_emergency?: boolean;
  created_at: string;
}

interface Session {
  id: string;
  title: string;
  updated_at: string;
  is_active: boolean;
}

export default function ChatPage() {
  const router = useRouter();
  const { user, isAuthenticated, isLoading: authLoading, logout } = useAuth();
  const { streamMessage, isStreaming, streamedText, metadata, error: streamError } = useSSE();

  // State
  const [sessions, setSessions] = useState<Session[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputText, setInputText] = useState("");
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);
  const [isLoadingMessages, setIsLoadingMessages] = useState(false);
  const [emergency, setEmergency] = useState<{ message: string; category?: string } | null>(null);
  const [isRecording, setIsRecording] = useState(false);
  const [audioLevel, setAudioLevel] = useState(0);
  const [transcript, setTranscript] = useState("");

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // Auto-scroll to bottom on new messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamedText]);

  // Redirect if not authenticated
  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      router.push("/login");
    }
  }, [authLoading, isAuthenticated, router]);

  // Load sessions on mount
  useEffect(() => {
    if (isAuthenticated) {
      loadSessions();
    }
  }, [isAuthenticated]);

  // Load messages when active session changes
  useEffect(() => {
    if (activeSessionId) {
      loadMessages(activeSessionId);
    }
  }, [activeSessionId]);

  const loadSessions = async () => {
    try {
      const data = await api.get<{ sessions: Session[] }>(
        API_ENDPOINTS.SESSIONS.LIST
      );
      setSessions(data.sessions);

      // Auto-select the most recent session
      if (data.sessions.length > 0 && !activeSessionId) {
        setActiveSessionId(data.sessions[0].id);
      }
    } catch (err) {
      console.error("Failed to load sessions:", err);
    }
  };

  const loadMessages = async (sessionId: string) => {
    setIsLoadingMessages(true);
    try {
      const data = await api.get<{ messages: Message[] }>(
        API_ENDPOINTS.SESSIONS.MESSAGES(sessionId)
      );
      setMessages(data.messages);
    } catch (err) {
      console.error("Failed to load messages:", err);
    } finally {
      setIsLoadingMessages(false);
    }
  };

  const createSession = async () => {
    try {
      const data = await api.post<{ session: Session }>(
        API_ENDPOINTS.SESSIONS.CREATE,
        { title: "New Conversation" }
      );
      setSessions((prev) => [data.session, ...prev]);
      setActiveSessionId(data.session.id);
      setMessages([]);
    } catch (err) {
      console.error("Failed to create session:", err);
    }
  };

  const deleteSession = async (sessionId: string) => {
    try {
      await api.delete(API_ENDPOINTS.SESSIONS.DELETE(sessionId));
      setSessions((prev) => prev.filter((s) => s.id !== sessionId));
      if (activeSessionId === sessionId) {
        setActiveSessionId(null);
        setMessages([]);
      }
    } catch (err) {
      console.error("Failed to delete session:", err);
    }
  };

  const handleSendMessage = useCallback(async () => {
    if (!inputText.trim() || isStreaming || !activeSessionId) return;

    const userMessage: Message = {
      id: `temp-${Date.now()}`,
      role: "user",
      content: inputText.trim(),
      created_at: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMessage]);
    const messageText = inputText.trim();
    setInputText("");

    // Auto-resize textarea
    if (inputRef.current) {
      inputRef.current.style.height = "auto";
    }

    // Stream the response
    await streamMessage(activeSessionId, messageText);

    // Reload messages to get the persisted versions with IDs
    await loadMessages(activeSessionId);
    await loadSessions();
  }, [inputText, isStreaming, activeSessionId, streamMessage]);

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const handleTextareaChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInputText(e.target.value);
    // Auto-resize
    e.target.style.height = "auto";
    e.target.style.height = Math.min(e.target.scrollHeight, 150) + "px";
  };

  if (authLoading) {
    return (
      <div className={styles.loadingScreen}>
        <div className="spinner" style={{ width: 40, height: 40 }} />
        <p>Loading MedAssist AI...</p>
      </div>
    );
  }

  return (
    <div className={styles.container}>
      {/* Emergency Banner */}
      {emergency && (
        <EmergencyBanner
          message={emergency.message}
          category={emergency.category}
          onDismiss={() => setEmergency(null)}
        />
      )}

      {/* Sidebar */}
      <Sidebar
        sessions={sessions}
        activeSessionId={activeSessionId}
        onSelectSession={setActiveSessionId}
        onNewSession={createSession}
        onDeleteSession={deleteSession}
        isOpen={isSidebarOpen}
        onToggle={() => setIsSidebarOpen(!isSidebarOpen)}
      />

      {/* Main Chat Area */}
      <main className={styles.main}>
        {/* Header */}
        <header className={styles.header}>
          <button
            className={styles.menuBtn}
            onClick={() => setIsSidebarOpen(true)}
            aria-label="Open sidebar"
          >
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <line x1="3" y1="6" x2="21" y2="6" />
              <line x1="3" y1="12" x2="21" y2="12" />
              <line x1="3" y1="18" x2="21" y2="18" />
            </svg>
          </button>

          <div className={styles.headerCenter}>
            <h1 className={styles.headerTitle}>
              {sessions.find((s) => s.id === activeSessionId)?.title || "MedAssist AI"}
            </h1>
            {isStreaming && (
              <span className={styles.streamingBadge}>
                <span className={styles.streamingDot} />
                Generating...
              </span>
            )}
          </div>

          <div className={styles.headerActions}>
            {metadata?.ttft_ms && (
              <span className={styles.ttftBadge} title="Time to First Token">
                ⚡ {Math.round(metadata.ttft_ms)}ms
              </span>
            )}
            <button
              className={`btn btn-ghost btn-sm ${styles.logoutBtn}`}
              onClick={logout}
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
                <polyline points="16,17 21,12 16,7" />
                <line x1="21" y1="12" x2="9" y2="12" />
              </svg>
            </button>
          </div>
        </header>

        {/* Messages Area */}
        <div className={styles.messagesArea}>
          {!activeSessionId ? (
            <div className={styles.welcomeState}>
              <div className={styles.welcomeIcon}>
                <svg width="48" height="48" viewBox="0 0 40 40" fill="none">
                  <rect width="40" height="40" rx="12" fill="url(#welcome-grad)" />
                  <path d="M20 10v20M10 20h20" stroke="white" strokeWidth="3" strokeLinecap="round" />
                  <defs>
                    <linearGradient id="welcome-grad" x1="0" y1="0" x2="40" y2="40">
                      <stop stopColor="hsl(168, 80%, 50%)" />
                      <stop offset="1" stopColor="hsl(210, 90%, 60%)" />
                    </linearGradient>
                  </defs>
                </svg>
              </div>
              <h2>Welcome to MedAssist AI</h2>
              <p>Your intelligent medical information assistant</p>
              <button className="btn btn-primary btn-lg" onClick={createSession}>
                Start a Conversation
              </button>
            </div>
          ) : isLoadingMessages ? (
            <div className={styles.loadingMessages}>
              {[1, 2, 3].map((i) => (
                <div key={i} className={`skeleton ${styles.messageSkeleton}`} />
              ))}
            </div>
          ) : (
            <div className={styles.messagesList}>
              {messages.length === 0 && (
                <div className={styles.emptyChat}>
                  <p className={styles.emptyChatText}>
                    👋 Hi{user?.display_name ? `, ${user.display_name}` : ""}! How can I help you today?
                  </p>
                  <div className={styles.suggestions}>
                    {[
                      "What are common causes of headaches?",
                      "How can I improve my sleep quality?",
                      "What questions should I ask my doctor about my symptoms?",
                    ].map((suggestion) => (
                      <button
                        key={suggestion}
                        className={styles.suggestionChip}
                        onClick={() => {
                          setInputText(suggestion);
                          inputRef.current?.focus();
                        }}
                      >
                        {suggestion}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {messages.map((msg) => (
                <MessageBubble key={msg.id} message={msg} />
              ))}

              {/* Streaming response */}
              {isStreaming && streamedText && (
                <MessageBubble
                  message={{
                    id: "streaming",
                    role: "assistant",
                    content: streamedText,
                    created_at: new Date().toISOString(),
                  }}
                  isStreaming
                />
              )}

              {streamError && (
                <div className={styles.streamError}>
                  <span>⚠️</span> {streamError}
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>
          )}
        </div>

        {/* Input Area */}
        {activeSessionId && (
          <div className={styles.inputArea}>
            <div className={styles.inputContainer}>
              <textarea
                ref={inputRef}
                className={styles.inputField}
                placeholder="Describe your symptoms or ask a health question..."
                value={inputText}
                onChange={handleTextareaChange}
                onKeyDown={handleKeyDown}
                rows={1}
                disabled={isStreaming}
                id="chat-input"
              />

              <div className={styles.inputActions}>
                <AudioRecorder
                  isRecording={isRecording}
                  audioLevel={audioLevel}
                  transcript={transcript}
                  onStartRecording={() => setIsRecording(true)}
                  onStopRecording={() => {
                    setIsRecording(false);
                    if (transcript) {
                      setInputText(transcript);
                      setTranscript("");
                    }
                  }}
                  disabled={isStreaming}
                />

                <button
                  className={`${styles.sendBtn} ${inputText.trim() ? styles.sendBtnActive : ""}`}
                  onClick={handleSendMessage}
                  disabled={!inputText.trim() || isStreaming}
                  aria-label="Send message"
                  id="send-button"
                >
                  {isStreaming ? (
                    <div className="spinner" />
                  ) : (
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                      <line x1="22" y1="2" x2="11" y2="13" />
                      <polygon points="22,2 15,22 11,13 2,9" />
                    </svg>
                  )}
                </button>
              </div>
            </div>

            <p className={styles.disclaimer}>
              ⚕️ AI assistant — not a substitute for professional medical advice
            </p>
          </div>
        )}
      </main>
    </div>
  );
}
