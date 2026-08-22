/**
 * AI-MedAssist — Route Protection Middleware
 *
 * Protects dashboard routes and redirects authenticated users
 * away from auth pages.
 */

import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

// Routes that require authentication
const PROTECTED_ROUTES = ["/chat", "/history"];

// Routes only for unauthenticated users
const AUTH_ROUTES = ["/login", "/register"];

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;

  // Check for JWT access token cookie
  // flask-jwt-extended sets cookie named "access_token_cookie"
  const hasToken = request.cookies.has("access_token_cookie");

  // Protected routes — redirect to login if not authenticated
  if (PROTECTED_ROUTES.some((route) => pathname.startsWith(route))) {
    if (!hasToken) {
      const loginUrl = new URL("/login", request.url);
      loginUrl.searchParams.set("redirect", pathname);
      return NextResponse.redirect(loginUrl);
    }
  }

  // Auth routes — redirect to chat if already authenticated
  if (AUTH_ROUTES.some((route) => pathname.startsWith(route))) {
    if (hasToken) {
      return NextResponse.redirect(new URL("/chat", request.url));
    }
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/chat/:path*", "/history/:path*", "/login", "/register"],
};
