import { io } from "socket.io-client";
import { getAuthToken } from "../Api/Axios.js";

let socket;

const resolveSocketUrl = () => {
  const envUrl = import.meta.env.VITE_SOCKET_URL;
  if (typeof window !== "undefined") {
    const { protocol, origin } = window.location;
    if (protocol === "http:" || protocol === "https:") {
      if (!import.meta.env.DEV && (!envUrl || /^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?/i.test(envUrl))) {
        return origin;
      }
    }
  }
  return envUrl || "http://localhost:5000";
};

export const getSocket = () => {
  if (!socket) {
    socket = io(resolveSocketUrl(), {
      withCredentials: true,
      autoConnect: false,
      auth: (cb) => cb({ token: getAuthToken() }),
    });
  }
  return socket;
};

export const disconnectSocket = () => socket?.disconnect();
