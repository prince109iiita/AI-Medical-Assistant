"use client";

/**
 * AI-MedAssist — Message Bubble Component
 *
 * Displays a single chat message with differentiated styles
 * for user vs assistant messages and emergency alerts.
 */

import React from "react";
import styles from "./MessageBubble.module.css";

interface Message {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  is_emergency?: boolean;
  created_at: string;
}

interface MessageBubbleProps {
  message: Message;
  isStreaming?: boolean;
}

export default function MessageBubble({ message, isStreaming }: MessageBubbleProps) {
  const isUser = message.role === "user";
  const isEmergency = message.is_emergency;

  const formatTime = (iso: string) => {
    try {
      return new Date(iso).toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
      });
    } catch {
      return "";
    }
  };

  return (
    <div
      className={`${styles.bubble} ${isUser ? styles.user : styles.assistant} ${
        isEmergency ? styles.emergency : ""
      }`}
    >
      {/* Avatar */}
      <div className={styles.avatar}>
        {isUser ? (
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
            <circle cx="12" cy="7" r="4" />
          </svg>
        ) : (
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <rect x="3" y="3" width="18" height="18" rx="4" />
            <path d="M12 8v8M8 12h8" strokeLinecap="round" />
          </svg>
        )}
      </div>

      {/* Content */}
      <div className={styles.content}>
        <div className={styles.header}>
          <span className={styles.role}>
            {isUser ? "You" : "MedAssist AI"}
          </span>
          <span className={styles.time}>{formatTime(message.created_at)}</span>
        </div>

        <div className={styles.text}>
          {/* Simple markdown-like rendering */}
          {message.content.split("\n").map((line, i) => {
            if (line.startsWith("# ")) {
              return <h3 key={i} className={styles.heading}>{line.slice(2)}</h3>;
            }
            if (line.startsWith("## ")) {
              return <h4 key={i} className={styles.subheading}>{line.slice(3)}</h4>;
            }
            if (line.startsWith("- ") || line.startsWith("• ")) {
              return (
                <div key={i} className={styles.listItem}>
                  <span className={styles.bullet}>•</span>
                  {renderInlineFormatting(line.slice(2))}
                </div>
              );
            }
            if (line.startsWith("---")) {
              return <hr key={i} className={styles.divider} />;
            }
            if (line.trim() === "") {
              return <div key={i} className={styles.spacer} />;
            }
            return <p key={i}>{renderInlineFormatting(line)}</p>;
          })}
          {isStreaming && <span className={styles.cursor}>▊</span>}
        </div>

        {/* Emergency badge */}
        {isEmergency && (
          <div className={styles.emergencyBadge}>
            🚨 Emergency Response
          </div>
        )}
      </div>
    </div>
  );
}

function renderInlineFormatting(text: string): React.ReactNode {
  // Bold: **text**
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, i) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return <strong key={i}>{part.slice(2, -2)}</strong>;
    }
    return part;
  });
}
