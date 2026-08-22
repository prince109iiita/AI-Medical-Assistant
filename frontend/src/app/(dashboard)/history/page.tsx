"use client";

/**
 * AI-MedAssist — Session History Page
 *
 * Browse past conversations with search and session details.
 */

import React, { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/context/AuthContext";
import { api } from "@/lib/api";
import { API_ENDPOINTS } from "@/lib/constants";
import styles from "./history.module.css";

interface Session {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export default function HistoryPage() {
  const router = useRouter();
  const { isAuthenticated, isLoading } = useAuth();
  const [sessions, setSessions] = useState<Session[]>([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [isLoadingSessions, setIsLoadingSessions] = useState(true);

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      router.push("/login");
    }
  }, [isLoading, isAuthenticated, router]);

  useEffect(() => {
    if (isAuthenticated) {
      loadSessions();
    }
  }, [isAuthenticated]);

  const loadSessions = async () => {
    try {
      const data = await api.get<{ sessions: Session[] }>(
        `${API_ENDPOINTS.SESSIONS.LIST}?per_page=50`
      );
      setSessions(data.sessions);
    } catch (err) {
      console.error("Failed to load sessions:", err);
    } finally {
      setIsLoadingSessions(false);
    }
  };

  const filteredSessions = sessions.filter((s) =>
    s.title.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const formatDate = (iso: string) => {
    try {
      return new Date(iso).toLocaleDateString(undefined, {
        year: "numeric",
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
    } catch {
      return "";
    }
  };

  return (
    <div className={styles.container}>
      <div className={styles.content}>
        <header className={styles.header}>
          <div>
            <h1 className={styles.title}>Conversation History</h1>
            <p className={styles.subtitle}>
              Browse your past conversations with MedAssist AI
            </p>
          </div>
          <button
            className="btn btn-primary"
            onClick={() => router.push("/chat")}
          >
            ← Back to Chat
          </button>
        </header>

        <div className={styles.searchBar}>
          <svg className={styles.searchIcon} width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="11" cy="11" r="8" />
            <line x1="21" y1="21" x2="16.65" y2="16.65" />
          </svg>
          <input
            className={styles.searchInput}
            type="text"
            placeholder="Search conversations..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            id="history-search"
          />
        </div>

        {isLoadingSessions ? (
          <div className={styles.grid}>
            {[1, 2, 3, 4, 5, 6].map((i) => (
              <div key={i} className={`skeleton ${styles.cardSkeleton}`} />
            ))}
          </div>
        ) : filteredSessions.length === 0 ? (
          <div className={styles.empty}>
            <p>No conversations found</p>
          </div>
        ) : (
          <div className={styles.grid}>
            {filteredSessions.map((session) => (
              <button
                key={session.id}
                className={`glass-card ${styles.sessionCard}`}
                onClick={() => router.push(`/chat?session=${session.id}`)}
              >
                <div className={styles.cardIcon}>
                  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
                  </svg>
                </div>
                <h3 className={styles.cardTitle}>{session.title}</h3>
                <p className={styles.cardDate}>{formatDate(session.updated_at)}</p>
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
