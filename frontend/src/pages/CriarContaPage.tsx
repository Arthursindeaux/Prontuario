import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { AxiosError } from "axios";
import {
  Alert,
  Anchor,
  Box,
  Button,
  Center,
  Input,
  Paper,
  PasswordInput,
  SegmentedControl,
  Stack,
  Text,
  TextInput,
  ThemeIcon,
  Title,
} from "@mantine/core";
import { useForm } from "@mantine/form";
import { IconStethoscope } from "@tabler/icons-react";
import { api } from "../lib/api";

// Label em negrito acima de cada campo — mesmo padrão do LoginPage.
const inputStyles = { label: { fontWeight: 600, marginBottom: 6 } };

// O SegmentedControl fala o mesmo vocabulário do backend e do /me/:
// "doctor" / "secretary". Rótulos em PT só pra exibição.
type Role = "doctor" | "secretary";

/**
 * Extrai UMA mensagem legível do corpo de erro do DRF.
 * O RegistroSerializer levanta ValidationError(string) em validate() → cai em
 * "non_field_errors"; erros de campo (ex.: role inválido) vêm por chave.
 */
function mensagemDoBackend(e: unknown): string | null {
  const err = e as AxiosError<Record<string, unknown>>;
  const data = err.response?.data;
  if (!data || typeof data !== "object") return null;

  const primeiro = (v: unknown): string | null =>
    Array.isArray(v) ? String(v[0]) : typeof v === "string" ? v : null;

  if ("non_field_errors" in data) return primeiro(data.non_field_errors);
  const primeiraChave = Object.values(data)[0];
  return primeiro(primeiraChave);
}

export function CriarContaPage() {
  const navigate = useNavigate();
  const [erro, setErro] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  const form = useForm({
    initialValues: {
      nome_completo: "",
      email: "",
      senha: "",
      confirmacao_senha: "",
      role: "doctor" as Role,
    },
    validate: {
      nome_completo: (v) => (v.trim() ? null : "Preencha todos os campos"),
      email: (v) =>
        !v.trim()
          ? "Preencha todos os campos"
          : /^\S+@\S+\.\S+$/.test(v)
            ? null
            : "E-mail inválido",
      senha: (v) =>
        !v
          ? "Preencha todos os campos"
          : v.length < 6
            ? "A senha deve ter no mínimo 6 caracteres"
            : null,
      confirmacao_senha: (v, values) =>
        !v
          ? "Preencha todos os campos"
          : v !== values.senha
            ? "As senhas não coincidem"
            : null,
    },
  });

  async function handleSubmit(values: typeof form.values) {
    setErro(null);
    setEnviando(true);
    try {
      await api.post("/api/registro/", values);
      // A conta nasce ativa (backend sem confirmação de e-mail por ora).
      // Redireciona pro login com um aviso de sucesso — previsível e simples.
      navigate("/login", {
        replace: true,
        state: {
          sucesso: "Conta criada com sucesso! Faça login para continuar.",
        },
      });
    } catch (e) {
      setErro(
        mensagemDoBackend(e) ??
          "Não foi possível criar a conta. Tente novamente.",
      );
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Box mih="100vh" bg="#F5F7FA">
      <Center mih="100vh" p="md">
        <Stack align="center" gap="xl" w="100%" maw={420}>
          {/* Marca */}
          <Stack align="center" gap="xs">
            <ThemeIcon size={72} radius={16} color="brand">
              <IconStethoscope size={38} stroke={1.8} />
            </ThemeIcon>
            <Title order={1} fw={700} ta="center">
              Criar conta
            </Title>
            <Text c="dimmed" size="lg" ta="center">
              Prontuário Eletrônico
            </Text>
          </Stack>

          {/* Card do formulário */}
          <Paper
            withBorder
            shadow="sm"
            radius={12}
            p="xl"
            w="100%"
            style={{ borderColor: "#E9ECEF" }}
          >
            <form onSubmit={form.onSubmit(handleSubmit)}>
              <Stack gap="md">
                {erro && (
                  <Alert color="red" variant="light">
                    {erro}
                  </Alert>
                )}

                <TextInput
                  label="Nome completo"
                  placeholder="Dra. Ana Silva"
                  variant="filled"
                  radius="md"
                  size="md"
                  autoComplete="name"
                  styles={inputStyles}
                  {...form.getInputProps("nome_completo")}
                />

                <TextInput
                  label="E-mail"
                  placeholder="medico@clinica.com"
                  variant="filled"
                  radius="md"
                  size="md"
                  autoComplete="email"
                  styles={inputStyles}
                  {...form.getInputProps("email")}
                />

                <PasswordInput
                  label="Senha"
                  placeholder="Mínimo de 6 caracteres"
                  variant="filled"
                  radius="md"
                  size="md"
                  autoComplete="new-password"
                  styles={inputStyles}
                  {...form.getInputProps("senha")}
                />

                <PasswordInput
                  label="Confirmar senha"
                  placeholder="Repita a senha"
                  variant="filled"
                  radius="md"
                  size="md"
                  autoComplete="new-password"
                  styles={inputStyles}
                  {...form.getInputProps("confirmacao_senha")}
                />

                <Input.Wrapper label="Você é" styles={inputStyles}>
                  <SegmentedControl
                    fullWidth
                    radius="md"
                    size="md"
                    color="brand"
                    data={[
                      { label: "Médico", value: "doctor" },
                      { label: "Secretária", value: "secretary" },
                    ]}
                    {...form.getInputProps("role")}
                  />
                </Input.Wrapper>

                <Button
                  type="submit"
                  loading={enviando}
                  fullWidth
                  size="md"
                  radius="md"
                  fw={700}
                >
                  Criar conta
                </Button>
              </Stack>
            </form>
          </Paper>

          {/* Rodapé */}
          <Text size="sm" c="dimmed" ta="center">
            Já tem conta?{" "}
            <Anchor fw={600} onClick={() => navigate("/login")}>
              Entrar
            </Anchor>
          </Text>
        </Stack>
      </Center>
    </Box>
  );
}
