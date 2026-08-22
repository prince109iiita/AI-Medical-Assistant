"use client";

/**
 * AI-MedAssist — Sidebar Component
 *
 * Session list with date grouping, new chat button, and navigation.
 */

import React from "react";
import styles from "./Sidebar.module.css";

interface Session {
  id: string;
  title: string;
  updated_at: string;
  is_active: boolean;
}

interface SidebarProps {
  sessions: Session[];
  activeSessionId: string | null;
  onSelectSession: (id: string) => void;
  onNewSession: () => void;
  onDeleteSession: (id: string) => void;
  isOpen: boolean;
  onToggle: () => void;
}

export default function Sidebar({
  sessions,
  activeSessionId,
  onSelectSession,
  onNewSession,
  onDeleteSession,
  isOpen,
  onToggle,
}: SidebarProps) {
  const groupedSessions = groupByDate(sessions);

  return (
    <>
      {/* Mobile overlay */}
      {isOpen && <div className={styles.overlay} onClick={onToggle} />}

      <aside className={`${styles.sidebar} ${isOpen ? styles.open : ""}`}>
        {/* Header */}
        <div className={styles.header}>
          <div className={styles.brand}>
            <svg width="28" height="28" viewBox="0 0 40 40" fill="none">
              <rect width="40" height="40" rx="10" fill="url(#sb-grad)" />
              <path d="M20 10v20M10 20h20" stroke="white" strokeWidth="3" strokeLinecap="round" />
              <defs>
                <linearGradient id="sb-grad" x1="0" y1="0" x2="40" y2="40">
                  <stop stopColor="hsl(168, 80%, 50%)" />
                  <stop offset="1" stopColor="hsl(210, 90%, 60%)" />
                </linearGradient>
              </defs>
            </svg>
            <span className={styles.brandName}>MedAssist</span>
          </div>

          <button className={styles.closeBtn} onClick={onToggle} aria-label="Close sidebar">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        </div>

        {/* New Chat Button */}
        <button
          className={`btn btn-primary ${styles.newChatBtn}`}
          onClick={onNewSession}
          id="new-chat-button"
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
            <line x1="12" y1="5" x2="12" y2="19" />
            <line x1="5" y1="12" x2="19" y2="12" />
          </svg>
          New Conversation
        </button>

        {/* Session List */}
        <div className={styles.sessionList}>
          {Object.entries(groupedSessions).map(([group, groupSessions]) => (
            <div key={group} className={styles.group}>
              <h3 className={styles.groupTitle}>{group}</h3>
              {groupSessions.map((session) => (
                <button
                  key={session.id}
                  className={`${styles.sessionItem} ${
                    session.id === activeSessionId ? styles.active : ""
                  }`}
                  onClick={() => onSelectSession(session.id)}
                >
                  <svg className={styles.sessionIcon} width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
                  </svg>
                  <span className={`${styles.sessionTitle} truncate`}>
                    {session.title}
                  </span>
                  <button
                    className={styles.deleteBtn}
                    onClick={(e) => {
                      e.stopPropagation();
                      onDeleteSession(session.id);
                    }}
                    aria-label="Delete session"
                  >
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                      <path d="M3 6h18M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
                    </svg>
                  </button>
                </button>
              ))}
            </div>
          ))}

          {sessions.length === 0 && (
            <div className={styles.empty}>
              <p>No conversations yet</p>
              <p className={styles.emptyHint}>Start a new conversation to begin</p>
            </div>
          )}
        </div>
      </aside>
    </>
  );
}

function groupByDate(sessions: Session[]): Record<string, Session[]> {
  const groups: Record<string, Session[]> = {};
  const now = new Date();
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const yesterday = new Date(today.getTime() - 86400000);
  const weekAgo = new Date(today.getTime() - 7 * 86400000);

  for (const session of sessions) {
    const date = new Date(session.updated_at);
    let group: string;

    if (date >= today) {
      group = "Today";
    } else if (date >= yesterday) {
      group = "Yesterday";
    } else if (date >= weekAgo) {
      group = "This Week";
    } else {
      group = "Older";
    }

    if (!groups[group]) groups[group] = [];
    groups[group].push(session);
  }

  return groups;
}
