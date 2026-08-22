/**
 * AI-MedAssist — API Client
 *
 * Fetch wrapper with automatic JWT handling via cookies,
 * JSON parsing, and error normalization.
 */

import { API_URL } from "./constants";

interface ApiOptions extends RequestInit {
  skipAuth?: boolean;
}

interface ApiError {
  error: string;
  message?: string;
  details?: string[];
  status: number;
}

class ApiClient {
  private baseUrl: string;

  constructor(baseUrl: string) {
    this.baseUrl = baseUrl;
  }

  private async request<T>(
    endpoint: string,
    options: ApiOptions = {}
  ): Promise<T> {
    const { skipAuth, ...fetchOptions } = options;

    const config: RequestInit = {
      ...fetchOptions,
      credentials: "include", // Send cookies with every request
      headers: {
        "Content-Type": "application/json",
        ...fetchOptions.headers,
      },
    };

    const response = await fetch(`${this.baseUrl}${endpoint}`, config);

    if (!response.ok) {
      let errorBody: Partial<ApiError> = {};
      try {
        errorBody = await response.json();
      } catch {
        errorBody = { error: response.statusText };
      }

      const error: ApiError = {
        error: errorBody.error || "Request failed",
        message: errorBody.message,
        details: errorBody.details,
        status: response.status,
      };

      throw error;
    }

    // Handle 204 No Content
    if (response.status === 204) {
      return {} as T;
    }

    return response.json();
  }

  async get<T>(endpoint: string, options?: ApiOptions): Promise<T> {
    return this.request<T>(endpoint, { ...options, method: "GET" });
  }

  async post<T>(
    endpoint: string,
    data?: unknown,
    options?: ApiOptions
  ): Promise<T> {
    return this.request<T>(endpoint, {
      ...options,
      method: "POST",
      body: data ? JSON.stringify(data) : undefined,
    });
  }

  async put<T>(
    endpoint: string,
    data?: unknown,
    options?: ApiOptions
  ): Promise<T> {
    return this.request<T>(endpoint, {
      ...options,
      method: "PUT",
      body: data ? JSON.stringify(data) : undefined,
    });
  }

  async delete<T>(endpoint: string, options?: ApiOptions): Promise<T> {
    return this.request<T>(endpoint, { ...options, method: "DELETE" });
  }
}

export const api = new ApiClient(API_URL);
export type { ApiError };
