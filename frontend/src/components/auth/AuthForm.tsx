"use client";

/**
 * AI-MedAssist — Auth Form Component
 *
 * Shared login/register form with animated gradient background,
 * real-time validation, and error handling.
 */

import React, { useState, FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/context/AuthContext";
import styles from "./AuthForm.module.css";

interface AuthFormProps {
  mode: "login" | "register";
}

export default function AuthForm({ mode }: AuthFormProps) {
  const router = useRouter();
  const { login, register, error: authError, isLoading, clearError } = useAuth();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [localError, setLocalError] = useState("");

  const isLogin = mode === "login";

  const validate = (): boolean => {
    setLocalError("");

    if (!email || !email.includes("@")) {
      setLocalError("Please enter a valid email address");
      return false;
    }
    if (!password || password.length < 8) {
      setLocalError("Password must be at least 8 characters");
      return false;
    }
    if (!isLogin) {
      if (!displayName || displayName.length < 2) {
        setLocalError("Display name must be at least 2 characters");
        return false;
      }
      if (password !== confirmPassword) {
        setLocalError("Passwords do not match");
        return false;
      }
    }
    return true;
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    clearError();

    if (!validate()) return;

    try {
      if (isLogin) {
        await login(email, password);
      } else {
        await register(email, password, displayName);
      }
      router.push("/chat");
    } catch {
      // Error is handled by AuthContext
    }
  };

  const displayError = localError || authError;

  const getPasswordStrength = (pwd: string): { label: string; color: string; width: string } => {
    if (pwd.length === 0) return { label: "", color: "", width: "0%" };
    if (pwd.length < 8) return { label: "Weak", color: "var(--accent-danger)", width: "25%" };
    if (pwd.length < 12) return { label: "Fair", color: "var(--accent-warning)", width: "50%" };
    const hasUpper = /[A-Z]/.test(pwd);
    const hasNumber = /\d/.test(pwd);
    const hasSpecial = /[!@#$%^&*]/.test(pwd);
    if (hasUpper && hasNumber && hasSpecial)
      return { label: "Strong", color: "var(--accent-success)", width: "100%" };
    return { label: "Good", color: "var(--accent-primary)", width: "75%" };
  };

  const strength = getPasswordStrength(password);

  return (
    <div className={styles.container}>
      {/* Animated gradient background */}
      <div className="gradient-bg">
        <div className="gradient-orb gradient-orb-1" />
        <div className="gradient-orb gradient-orb-2" />
        <div className="gradient-orb gradient-orb-3" />
      </div>

      <div className={styles.formWrapper}>
        {/* Logo / Brand */}
        <div className={styles.brand}>
          <div className={styles.logoIcon}>
            <svg width="40" height="40" viewBox="0 0 40 40" fill="none">
              <rect width="40" height="40" rx="12" fill="url(#logo-grad)" />
              <path d="M20 10v20M10 20h20" stroke="white" strokeWidth="3" strokeLinecap="round" />
              <defs>
                <linearGradient id="logo-grad" x1="0" y1="0" x2="40" y2="40">
                  <stop stopColor="hsl(168, 80%, 50%)" />
                  <stop offset="1" stopColor="hsl(210, 90%, 60%)" />
                </linearGradient>
              </defs>
            </svg>
          </div>
          <h1 className={styles.brandTitle}>MedAssist AI</h1>
          <p className={styles.brandSubtitle}>
            {isLogin
              ? "Welcome back. Sign in to continue."
              : "Create your account to get started."}
          </p>
        </div>

        {/* Form Card */}
        <form className={`glass-card ${styles.form}`} onSubmit={handleSubmit}>
          {displayError && (
            <div className={styles.errorBanner}>
              <span>⚠️</span> {displayError}
            </div>
          )}

          {!isLogin && (
            <div className={styles.fieldGroup}>
              <label className="input-label" htmlFor="displayName">
                Display Name
              </label>
              <input
                id="displayName"
                type="text"
                className={`input-field ${localError && !displayName ? "input-error" : ""}`}
                placeholder="Dr. Jane Smith"
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                autoComplete="name"
              />
            </div>
          )}

          <div className={styles.fieldGroup}>
            <label className="input-label" htmlFor="email">
              Email Address
            </label>
            <input
              id="email"
              type="email"
              className={`input-field ${localError && !email ? "input-error" : ""}`}
              placeholder="you@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete="email"
              autoFocus
            />
          </div>

          <div className={styles.fieldGroup}>
            <label className="input-label" htmlFor="password">
              Password
            </label>
            <input
              id="password"
              type="password"
              className={`input-field ${localError && !password ? "input-error" : ""}`}
              placeholder="••••••••"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete={isLogin ? "current-password" : "new-password"}
            />
            {!isLogin && password && (
              <div className={styles.strengthBar}>
                <div
                  className={styles.strengthFill}
                  style={{ width: strength.width, backgroundColor: strength.color }}
                />
                <span className={styles.strengthLabel} style={{ color: strength.color }}>
                  {strength.label}
                </span>
              </div>
            )}
          </div>

          {!isLogin && (
            <div className={styles.fieldGroup}>
              <label className="input-label" htmlFor="confirmPassword">
                Confirm Password
              </label>
              <input
                id="confirmPassword"
                type="password"
                className={`input-field ${localError && password !== confirmPassword ? "input-error" : ""}`}
                placeholder="••••••••"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                autoComplete="new-password"
              />
            </div>
          )}

          <button
            type="submit"
            className={`btn btn-primary btn-lg ${styles.submitBtn}`}
            disabled={isLoading}
          >
            {isLoading ? (
              <>
                <span className="spinner" /> Processing...
              </>
            ) : isLogin ? (
              "Sign In"
            ) : (
              "Create Account"
            )}
          </button>

          <p className={styles.switchText}>
            {isLogin ? (
              <>
                Don&apos;t have an account?{" "}
                <Link href="/register" className={styles.switchLink}>
                  Create one
                </Link>
              </>
            ) : (
              <>
                Already have an account?{" "}
                <Link href="/login" className={styles.switchLink}>
                  Sign in
                </Link>
              </>
            )}
          </p>
        </form>

        <p className={styles.disclaimer}>
          🔒 Your data is encrypted and never shared with third parties.
        </p>
      </div>
    </div>
  );
}
