import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { api, tokens, AUTH } from "./api";

/**
 * Ajuste este tipo ao que o seu endpoint /me/ (ou o payload do login)
 * devolve. Por ora cobre o mínimo que as telas precisam saber:
 * quem é a pessoa e qual o papel dela — o que decide médico vs. secretária.
 */
export type Role = "doctor" | "secretary";

export interface CurrentUser {
  id: number | string;
  name: string;
  email: string;
  role: Role;
}

interface AuthContextValue {
  user: CurrentUser | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<CurrentUser | null>(null);
  const [loading, setLoading] = useState(true);

  // Ao carregar o app: se já existe token guardado, recupera o usuário.
  // Se o /me/ ainda não existir no backend, comente este bloco e trate
  // o usuário só a partir do retorno do login.
  useEffect(() => {
    async function bootstrap() {
      if (!tokens.access) {
        setLoading(false);
        return;
      }
      try {
        const res = await api.get("/api/me/");
        setUser(res.data);
      } catch {
        tokens.clear();
      } finally {
        setLoading(false);
      }
    }
    bootstrap();
  }, []);

  // O interceptor de api.ts dispara este evento quando o refresh falha.
  useEffect(() => {
    function onForcedLogout() {
      setUser(null);
    }
    window.addEventListener("auth:logout", onForcedLogout);
    return () => window.removeEventListener("auth:logout", onForcedLogout);
  }, []);

  async function login(email: string, password: string) {
    const res = await api.post(AUTH.login, { email, password });
    // SimpleJWT devolve { access, refresh }. Se o seu login também
    // devolver o usuário no mesmo payload, aproveite aqui.
    tokens.set(res.data.access, res.data.refresh);

    if (res.data.user) {
      setUser(res.data.user);
    } else {
      const me = await api.get("/api/me/");
      setUser(me.data);
    }
  }

  function logout() {
    tokens.clear();
    setUser(null);
  }

  const value = useMemo(
    () => ({ user, loading, login, logout }),
    [user, loading],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth precisa estar dentro de <AuthProvider>");
  return ctx;
}
