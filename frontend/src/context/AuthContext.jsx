import { createContext, useEffect, useState } from "react";

const AuthContext = createContext(null);

const USE_MEMORY_STORAGE =
  (import.meta.env?.VITE_AUTH_STORAGE || "").trim().toLowerCase() === "memory";

let memoryToken = null;

function readStoredToken() {
  if (USE_MEMORY_STORAGE) {
    return memoryToken;
  }
  try {
    return localStorage.getItem("token");
  } catch {
    return memoryToken;
  }
}

function writeStoredToken(nextToken) {
  memoryToken = nextToken;
  if (USE_MEMORY_STORAGE) {
    return;
  }
  try {
    if (nextToken) {
      localStorage.setItem("token", nextToken);
    } else {
      localStorage.removeItem("token");
    }
    localStorage.removeItem("access_token");
  } catch {
    // Fallback to in-memory token if storage is unavailable.
  }
}

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => readStoredToken());

  useEffect(() => {
    if (USE_MEMORY_STORAGE) {
      return undefined;
    }
    const syncToken = () => setToken(readStoredToken());
    window.addEventListener("storage", syncToken);
    return () => window.removeEventListener("storage", syncToken);
  }, []);

  const login = (nextToken) => {
    if (nextToken) {
      writeStoredToken(nextToken);
      setToken(nextToken);
    }
  };

  const logout = () => {
    writeStoredToken(null);
    setToken(null);
  };

  return (
    <AuthContext.Provider
      value={{
        isAuthenticated: Boolean(token),
        token,
        login,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export default AuthContext;