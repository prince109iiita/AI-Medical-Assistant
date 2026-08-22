"use client";

/**
 * AI-MedAssist — Audio Recorder Component
 *
 * Circular record button with animated pulse, waveform visualization,
 * and live transcript preview.
 */

import React from "react";
import styles from "./AudioRecorder.module.css";

interface AudioRecorderProps {
  isRecording: boolean;
  audioLevel: number;
  transcript: string;
  onStartRecording: () => void;
  onStopRecording: () => void;
  disabled?: boolean;
}

export default function AudioRecorder({
  isRecording,
  audioLevel,
  transcript,
  onStartRecording,
  onStopRecording,
  disabled,
}: AudioRecorderProps) {
  const handleClick = () => {
    if (isRecording) {
      onStopRecording();
    } else {
      onStartRecording();
    }
  };

  return (
    <div className={styles.container}>
      {/* Waveform rings */}
      {isRecording && (
        <div className={styles.rings}>
          <div
            className={styles.ring}
            style={{
              transform: `scale(${1 + audioLevel * 0.5})`,
              opacity: 0.3 + audioLevel * 0.4,
            }}
          />
          <div
            className={styles.ring}
            style={{
              transform: `scale(${1 + audioLevel * 0.8})`,
              opacity: 0.2 + audioLevel * 0.2,
              animationDelay: "0.15s",
            }}
          />
          <div
            className={styles.ring}
            style={{
              transform: `scale(${1 + audioLevel * 1.1})`,
              opacity: 0.1 + audioLevel * 0.1,
              animationDelay: "0.3s",
            }}
          />
        </div>
      )}

      {/* Record Button */}
      <button
        className={`${styles.recordBtn} ${isRecording ? styles.recording : ""}`}
        onClick={handleClick}
        disabled={disabled}
        aria-label={isRecording ? "Stop recording" : "Start recording"}
        title={isRecording ? "Stop recording" : "Start recording"}
        id="audio-record-button"
      >
        {isRecording ? (
          <svg width="24" height="24" viewBox="0 0 24 24" fill="currentColor">
            <rect x="6" y="6" width="12" height="12" rx="2" />
          </svg>
        ) : (
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z" />
            <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
            <line x1="12" x2="12" y1="19" y2="22" />
          </svg>
        )}
      </button>

      {/* Live Transcript Preview */}
      {isRecording && transcript && (
        <div className={styles.transcriptPreview}>
          <span className={styles.transcriptDot} />
          <span className={styles.transcriptText}>{transcript}</span>
        </div>
      )}

      {/* Status Label */}
      <span className={styles.statusLabel}>
        {isRecording ? "Listening..." : "Hold to speak"}
      </span>
    </div>
  );
}
