# Prontuário Eletrônico

Sistema de prontuário eletrônico (médico + secretária). Backend Django + DRF,
frontend React/Vite/Mantine (ainda não iniciado).

## PRINCÍPIO CENTRAL — NUNCA VIOLAR
Dado **administrativo** e dado **clínico** vivem em models/tabelas SEPARADAS.
- O **médico** é dono de tudo.
- A **secretária** opera por vínculo (SecretariaMedico) e SÓ enxerga dado
  administrativo. NUNCA dado clínico.
- Isolamento é "fail closed": quem não pode ver recebe queryset vazio + 403,
  nunca um vazamento silencioso.
- A segurança mora na camada de dados (queryset + permission no backend),
  nunca só no frontend.

## Stack
- Django 6.0 + Django REST Framework + PostgreSQL 17
- Auth: JWT (djangorestframework-simplejwt) — endpoints em /api/token/
- Python 3.12 em venv, Windows
- python-decouple lendo .env (fora do git; .gitignore já cobre venv/.env/.pyc)
- API montada em /api/ via router do DRF (config/urls.py)

## Apps
accounts, pacientes, clinico, agenda, documentos, mensagens, listas, automacoes

## Convenções (seguir sempre)
- Todo model de negócio tem um dono (medico) rastreável para o filtro de queryset.
- ViewSets restringem registros em get_queryset:
  - médico  → medico=request.user
  - secretária → medicos aos quais ela está vinculada
- Permissions existentes em accounts/permissions.py:
  IsMedicoOuSecretariaVinculada, IsMedicoDono (+ helpers).
- Model administrativo PODE ir pro admin do Django.
- Model clínico NÃO vai pro admin. clinico/admin.py é deliberadamente vazio —
  manter assim em qualquer app clínico (documentos, exames, consultas).
- Todo app novo precisa de testes de isolamento (ver pacientes/ e clinico/).
- Nomes de domínio em português (Paciente, Agendamento, Consulta, etc.).

## Estado atual (implementado e testado)
- accounts: User(AbstractUser) com papel (MEDICO/SECRETARIA) e nome_completo;
  Medico (OneToOne User, pin 6 dígitos único = dono); SecretariaMedico (N:N).
- pacientes: Paciente (SÓ administrativo) — model, serializer, viewset, admin.
- clinico: DadosClinicos e Consulta (clínico) — models, serializers, viewsets.
  clinico/admin.py vazio de propósito.
- config/urls.py: router DRF em /api/ + /api/token/ (JWT).
- 13 testes de isolamento passando (pacientes 7, clinico 6).

## Ainda não feito
- Models: agenda, documentos, exames (modelos+pedidos), listas, mensagens,
  automações (confirmação WhatsApp 24h).
- Endpoints de provisionamento (criar médico/secretária/vínculo via API) e
  fluxo de PIN (secretária se vincula digitando PIN).
- Frontend.

## Como rodar / testar
- Ativar venv, depois `python manage.py test` (rodar sempre após mexer em
  models ou permissions — o isolamento é o que não pode quebrar).