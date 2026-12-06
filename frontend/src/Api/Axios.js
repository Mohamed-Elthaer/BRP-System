import axios from "axios";

const TOKEN_KEY = "auth:token";

export const getAuthToken = () => {
  try {
    return localStorage.getItem(TOKEN_KEY) || "";
  } catch {
    return "";
  }
};

export const setAuthToken = (token) => {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {}
};

export const clearAuthToken = () => setAuthToken("");

export const resolveApiBaseUrl = () => {
  const envUrl = import.meta.env.VITE_API_URL;
  if (typeof window !== "undefined") {
    const { protocol, origin } = window.location;
    if (protocol === "http:" || protocol === "https:") {
      if (!import.meta.env.DEV && (!envUrl || /^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?/i.test(envUrl))) {
        return `${origin}/api`;
      }
    }
  }
  return envUrl || "http://localhost:5000/api";
};

const api = axios.create({
  baseURL: resolveApiBaseUrl(),
  withCredentials: true, // التوكن في httpOnly cookie + Authorization fallback للديسكتوب
  timeout: 15000,
});

api.interceptors.request.use((config) => {
  const token = getAuthToken();
  if (token) {
    config.headers = config.headers || {};
    if (!config.headers.Authorization) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

// 401 على أي endpoint غير الدخول/الملف الشخصي/الخروج = الجلسة انتهت
api.interceptors.response.use(
  (res) => res,
  (error) => {
    const url = error.config?.url || "";
    const ignored =
      url.includes("/users/login") ||
      url.includes("/users/me") ||
      url.includes("/users/logout") ||
      url.includes("/users/setup-status");
    if (error.response?.status === 401 && !ignored) {
      window.dispatchEvent(new Event("auth:expired"));
    }
    return Promise.reject(error);
  },
);

export default api;
