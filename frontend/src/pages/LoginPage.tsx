import { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { AxiosError } from "axios";
import {
  Alert,
  Anchor,
  Box,
  Button,
  Center,
  Group,
  Paper,
  PasswordInput,
  Stack,
  Text,
  TextInput,
  ThemeIcon,
  Title,
} from "@mantine/core";
import { useForm } from "@mantine/form";
import { IconStethoscope } from "@tabler/icons-react";
import { useAuth } from "../lib/auth";

// Label em negrito acima de cada campo (protótipo).
const inputStyles = { label: { fontWeight: 600, marginBottom: 6 } };

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [erro, setErro] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);
  // Aviso vindo do CriarContaPage (ex.: "Conta criada com sucesso!").
  // Some assim que o usuário começa a digitar/enviar.
  const sucesso = (location.state as { sucesso?: string } | null)?.sucesso;

  const form = useForm({
    initialValues: { email: "", password: "" },
    validate: {
      email: (v) =>
        !v.trim()
          ? "Preencha todos os campos"
          : /^\S+@\S+\.\S+$/.test(v)
            ? null
            : "E-mail inválido",
      password: (v) => (v ? null : "Preencha todos os campos"),
    },
  });

  async function handleSubmit(values: typeof form.values) {
    setErro(null);
    setEnviando(true);
    try {
      await login(values.email, values.password);
      navigate("/"); // o roteamento por papel resolve o destino real
    } catch (e) {
      const err = e as AxiosError;
      // O texto vem do backend quando possível; senão, mensagem genérica.
      if (err.response?.status === 401) {
        setErro("E-mail ou senha inválidos");
      } else {
        setErro("Não foi possível entrar. Tente novamente.");
      }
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
              Prontuário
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
                {sucesso && !erro && (
                  <Alert color="green" variant="light">
                    {sucesso}
                  </Alert>
                )}
                {erro && (
                  <Alert color="red" variant="light">
                    {erro}
                  </Alert>
                )}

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
                  placeholder="Digite sua senha"
                  variant="filled"
                  radius="md"
                  size="md"
                  autoComplete="current-password"
                  styles={inputStyles}
                  {...form.getInputProps("password")}
                />

                <Group justify="flex-end" gap={0}>
                  <Anchor
                    size="sm"
                    fw={600}
                    onClick={() => navigate("/recuperar-senha")}
                  >
                    Esqueceu a senha?
                  </Anchor>
                </Group>

                <Button
                  type="submit"
                  loading={enviando}
                  fullWidth
                  size="md"
                  radius="md"
                  fw={700}
                >
                  Entrar
                </Button>
              </Stack>
            </form>
          </Paper>

          {/* Rodapé */}
          <Text size="sm" c="dimmed" ta="center">
            Não tem uma conta?{" "}
            <Anchor fw={600} onClick={() => navigate("/criar-conta")}>
              Criar conta
            </Anchor>
          </Text>
        </Stack>
      </Center>
    </Box>
  );
}
