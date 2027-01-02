import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000/api",
  timeout: 30000,
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("trustlens.token");
  if (token) config.headers.Authorization = `Token ${token}`;
  if (typeof FormData !== "undefined" && config.data instanceof FormData) {
    delete config.headers["Content-Type"];
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem("trustlens.token");
      window.dispatchEvent(new CustomEvent("trustlens:unauthorized"));
    }
    return Promise.reject(error);
  },
);

export function getApiError(error) {
  const status = error?.response?.status;
  if (status >= 500) {
    // A gateway or proxy page is not our API: never render its body in a form.
    return "TRUSTLENS is restarting or briefly unavailable. Try again in a minute.";
  }
  const body = error?.response?.data;
  if (typeof body?.error === "string") return body.error;
  if (body && typeof body === "object") {
    const messages = Object.entries(body).flatMap(([field, value]) => {
      const entries = Array.isArray(value) ? value : [value];
      return entries.map((message) => `${field}: ${typeof message === "string" ? message : JSON.stringify(message)}`);
    });
    if (messages.length) return messages.join(" · ");
  }
  if (!error?.response) return "The TRUSTLENS API could not be reached. Check that Django is running.";
  return `Request failed (${error.response.status}). Please try again.`;
}

export function listFromResponse(data) {
  if (Array.isArray(data)) return data;
  if (Array.isArray(data?.results)) return data.results;
  return [];
}

export default api;
