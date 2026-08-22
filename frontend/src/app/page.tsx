"use client";

/**
 * AI-MedAssist — Landing Page
 *
 * Premium marketing page with animated hero, feature cards,
 * tech stack showcase, and call-to-action.
 */

import React, { useEffect, useState } from "react";
import Link from "next/link";
import styles from "./landing.module.css";

const FEATURES = [
  {
    icon: "🎙️",
    title: "Voice-First Interface",
    description:
      "Speak naturally — our real-time speech recognition powered by AssemblyAI captures your symptoms with clinical accuracy.",
  },
  {
    icon: "⚡",
    title: "Instant Streaming Responses",
    description:
      "Responses stream token-by-token with 300-500ms time-to-first-token. No waiting, no loading screens.",
  },
  {
    icon: "🚨",
    title: "Emergency Detection",
    description:
      "Automatic triage identifies critical symptoms in under 5ms and immediately provides emergency guidance — no AI delay.",
  },
  {
    icon: "🛡️",
    title: "Privacy & Safety First",
    description:
      "Strict guardrails prevent diagnosis and prescription. Prompt injection defense. JWT-secured with encrypted data.",
  },
  {
    icon: "🧠",
    title: "Contextual Memory",
    description:
      "Maintains conversation history across sessions. Retrieves context in under 10ms for coherent, grounded responses.",
  },
  {
    icon: "🔄",
    title: "Resilient Architecture",
    description:
      "Circuit breaker pattern with exponential backoff ensures graceful degradation — never leaves you without a response.",
  },
];

const TECH_STACK = [
  { name: "Next.js 14", category: "Frontend" },
  { name: "Flask", category: "Backend" },
  { name: "PostgreSQL", category: "Database" },
  { name: "OpenAI GPT-4o", category: "AI Model" },
  { name: "AssemblyAI", category: "Speech-to-Text" },
  { name: "WebSockets", category: "Real-time" },
  { name: "SSE Streaming", category: "Low Latency" },
  { name: "JWT Auth", category: "Security" },
];

export default function LandingPage() {
  const [isVisible, setIsVisible] = useState(false);

  useEffect(() => {
    setIsVisible(true);
  }, []);

  return (
    <div className={styles.page}>
      {/* Animated Background */}
      <div className="gradient-bg">
        <div className="gradient-orb gradient-orb-1" />
        <div className="gradient-orb gradient-orb-2" />
        <div className="gradient-orb gradient-orb-3" />
      </div>

      {/* Navigation */}
      <nav className={styles.nav}>
        <div className={styles.navInner}>
          <div className={styles.navBrand}>
            <svg width="32" height="32" viewBox="0 0 40 40" fill="none">
              <rect width="40" height="40" rx="10" fill="url(#nav-grad)" />
              <path d="M20 10v20M10 20h20" stroke="white" strokeWidth="3" strokeLinecap="round" />
              <defs>
                <linearGradient id="nav-grad" x1="0" y1="0" x2="40" y2="40">
                  <stop stopColor="hsl(168, 80%, 50%)" />
                  <stop offset="1" stopColor="hsl(210, 90%, 60%)" />
                </linearGradient>
              </defs>
            </svg>
            <span className={styles.navBrandText}>MedAssist AI</span>
          </div>
          <div className={styles.navLinks}>
            <Link href="/login" className="btn btn-ghost">
              Sign In
            </Link>
            <Link href="/register" className="btn btn-primary">
              Get Started
            </Link>
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <section className={`${styles.hero} ${isVisible ? styles.visible : ""}`}>
        <div className={styles.heroBadge}>
          <span className={styles.heroBadgeDot} />
          AI-Powered Medical Assistant
        </div>

        <h1 className={styles.heroTitle}>
          Your Intelligent
          <br />
          <span className="text-gradient">Health Companion</span>
        </h1>

        <p className={styles.heroSubtitle}>
          A real-time conversational AI that helps you understand health topics,
          articulate symptoms for your doctor, and access emergency guidance — all
          through natural voice interaction.
        </p>

        <div className={styles.heroCta}>
          <Link href="/register" className="btn btn-primary btn-lg">
            Start a Free Conversation →
          </Link>
          <Link href="/login" className="btn btn-secondary btn-lg">
            Sign In
          </Link>
        </div>

        {/* Performance Stats */}
        <div className={styles.stats}>
          <div className={styles.stat}>
            <span className={styles.statValue}>300ms</span>
            <span className={styles.statLabel}>Time to First Token</span>
          </div>
          <div className={styles.statDivider} />
          <div className={styles.stat}>
            <span className={styles.statValue}>&lt;5ms</span>
            <span className={styles.statLabel}>Emergency Detection</span>
          </div>
          <div className={styles.statDivider} />
          <div className={styles.stat}>
            <span className={styles.statValue}>&lt;10ms</span>
            <span className={styles.statLabel}>Context Retrieval</span>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className={styles.features}>
        <h2 className={styles.sectionTitle}>
          Built for <span className="text-gradient">Real-World Medicine</span>
        </h2>
        <p className={styles.sectionSubtitle}>
          Every feature designed with medical safety and clinical workflows in mind
        </p>

        <div className={styles.featureGrid}>
          {FEATURES.map((feature, i) => (
            <div
              key={feature.title}
              className={`glass-card ${styles.featureCard}`}
              style={{ animationDelay: `${i * 0.1}s` }}
            >
              <span className={styles.featureIcon}>{feature.icon}</span>
              <h3 className={styles.featureTitle}>{feature.title}</h3>
              <p className={styles.featureDesc}>{feature.description}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Tech Stack Section */}
      <section className={styles.techSection}>
        <h2 className={styles.sectionTitle}>
          Production-Grade <span className="text-gradient">Tech Stack</span>
        </h2>
        <div className={styles.techGrid}>
          {TECH_STACK.map((tech) => (
            <div key={tech.name} className={styles.techChip}>
              <span className={styles.techName}>{tech.name}</span>
              <span className={styles.techCategory}>{tech.category}</span>
            </div>
          ))}
        </div>
      </section>

      {/* CTA Section */}
      <section className={styles.ctaSection}>
        <div className={`glass-card ${styles.ctaCard}`}>
          <h2 className={styles.ctaTitle}>
            Ready to Experience the Future of Medical AI?
          </h2>
          <p className={styles.ctaText}>
            Start your first conversation in seconds. No credit card required.
          </p>
          <Link href="/register" className="btn btn-primary btn-lg">
            Get Started Free →
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className={styles.footer}>
        <p>
          ⚕️ MedAssist AI is an educational tool. Always consult a licensed
          healthcare professional for medical advice.
        </p>
        <p className={styles.footerCopy}>
          © {new Date().getFullYear()} MedAssist AI. All rights reserved.
        </p>
      </footer>
    </div>
  );
}
