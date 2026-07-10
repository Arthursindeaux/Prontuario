import axios, { AxiosError } from "axios";
import type {
  AxiosRequestConfig,
  InternalAxiosRequestConfig,
} from "axios";

/**
 * ─────────────────────────────────────────────────────────────
 * PONTOS PARA CONFIRMAR NO SEU BACKEND
 * ─────────────────────────────────────────────────────────────
 * 1. BASE_URL: para onde o Django está servindo em dev.
 *    O padrão do runserver é http://127.0.0.1:8000.
 *
 * 2. AUTH.login / AUTH.refresh: as rotas exatas de login e refresh.
 *    Confirmadas em config/urls.py — SimpleJWT padrão:
 *      "/api/token/" e "/api/token/refresh/".
 * ─────────────────────────────────────────────────────────────
 */
const BASE_URL = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";

export const AUTH = {
  login: "/api/token/",
  refresh: "/api/token/refresh/",
} as const;

// ── Armazenamento de token ──────────────────────────────────────
// localStorage é o padrão prático para SPA. Contrapartida: fica
// exposto a XSS. A alternativa mais segura (cookie httpOnly) exige
// o backend setar o cookie — decisão que dá pra tomar depois sem
// mexer nas telas, porque tudo passa por aqui.
const ACCESS_KEY = "prontuario.access";
const REFRESH_KEY = "prontuario.refresh";

export const tokens = {
  get access() {
    return localStorage.getItem(ACCESS_KEY);
  },
  get refresh() {
    return localStorage.getItem(REFRESH_KEY);
  },
  set(access: string, refresh?: string) {
    localStorage.setItem(ACCESS_KEY, access);
    if (refresh) localStorage.setItem(REFRESH_KEY, refresh);
  },
  clear() {
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
  },
};

// ── Instância axios ─────────────────────────────────────────────
export const api = axios.create({ baseURL: BASE_URL });

// Anexa o access token em toda requisição autenticada.
api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const access = tokens.access;
  if (access) config.headers.Authorization = `Bearer ${access}`;
  return config;
});

// ── Refresh automático em 401 ───────────────────────────────────
// Quando o access expira, o Django devolve 401. Aqui a gente tenta
// renovar UMA vez com o refresh token e refaz a requisição original.
// Se o refresh também falhar, limpa tudo e joga pro login.
let refreshing: Promise<string | null> | null = null;

async function refreshAccess(): Promise<string | null> {
  const refresh = tokens.refresh;
  if (!refresh) return null;
  try {
    // Cliente "cru" (sem interceptors) pra não entrar em loop.
    const res = await axios.post(`${BASE_URL}${AUTH.refresh}`, { refresh });
    const newAccess: string = res.data.access;
    // SimpleJWT com ROTATE_REFRESH_TOKENS devolve um refresh novo também.
    const newRefresh: string | undefined = res.data.refresh;
    tokens.set(newAccess, newRefresh);
    return newAccess;
  } catch {
    tokens.clear();
    return null;
  }
}

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config as AxiosRequestConfig & {
      _retried?: boolean;
    };

    const isAuthCall =
      original?.url === AUTH.login || original?.url === AUTH.refresh;

    if (error.response?.status === 401 && !original._retried && !isAuthCall) {
      original._retried = true;

      // Garante um único refresh em voo mesmo com várias chamadas paralelas.
      refreshing = refreshing ?? refreshAccess();
      const newAccess = await refreshing;
      refreshing = null;

      if (newAccess) {
        original.headers = original.headers ?? {};
        (original.headers as Record<string, string>).Authorization =
          `Bearer ${newAccess}`;
        return api(original);
      }

      // Refresh falhou: sessão morta. O AuthProvider observa isso.
      window.dispatchEvent(new Event("auth:logout"));
    }

    return Promise.reject(error);
  },
);
