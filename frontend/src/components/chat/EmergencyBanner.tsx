"use client";

/**
 * AI-MedAssist — Emergency Banner
 *
 * Full-width alert banner shown when the triage system detects
 * a medical emergency. Cannot be dismissed for 10 seconds.
 */

import React, { useState, useEffect } from "react";
import styles from "./EmergencyBanner.module.css";

interface EmergencyBannerProps {
  message: string;
  category?: string;
  onDismiss: () => void;
}

export default function EmergencyBanner({
  message,
  category,
  onDismiss,
}: EmergencyBannerProps) {
  const [canDismiss, setCanDismiss] = useState(false);
  const [countdown, setCountdown] = useState(10);

  useEffect(() => {
    const timer = setInterval(() => {
      setCountdown((prev) => {
        if (prev <= 1) {
          setCanDismiss(true);
          clearInterval(timer);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);

    return () => clearInterval(timer);
  }, []);

  return (
    <div className={styles.banner} role="alert">
      <div className={styles.inner}>
        <div className={styles.iconPulse}>
          <span className={styles.icon}>🚨</span>
        </div>

        <div className={styles.content}>
          <h3 className={styles.title}>Emergency Detected</h3>
          <p className={styles.message}>{message}</p>

          <div className={styles.actions}>
            <a
              href="tel:911"
              className={`btn btn-danger btn-lg ${styles.callBtn}`}
              id="emergency-call-button"
            >
              📞 Call 911
            </a>

            {category === "psychiatric_emergency" && (
              <a
                href="tel:988"
                className={`btn btn-secondary btn-lg ${styles.crisisBtn}`}
                id="crisis-call-button"
              >
                💬 Call 988 Crisis Line
              </a>
            )}
          </div>
        </div>

        <button
          className={styles.dismissBtn}
          onClick={onDismiss}
          disabled={!canDismiss}
          aria-label="Dismiss emergency banner"
          id="emergency-dismiss-button"
        >
          {canDismiss ? (
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          ) : (
            <span className={styles.countdownText}>{countdown}s</span>
          )}
        </button>
      </div>
    </div>
  );
}
