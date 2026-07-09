"""Admin do app clínico: DELIBERADAMENTE VAZIO.

Dado clínico (DadosClinicos, Consulta, ExameModelo, PedidoExame) NÃO é
registrado no admin do Django.
Registrar criaria um CRUD clínico no admin genérico, cuja proteção dependeria
de acertar has_*_permission para todo papel — e um superuser ou is_staff mal
provisionado furaria o isolamento. Não registrar elimina a superfície inteira:
não existe rota de admin que alcance a tabela clínica.

O único caminho ao dado clínico é a API, guardada por IsMedicoDono (só o médico
dono passa). Um eventual acesso de auditoria ("break-glass") deve ser adicionado
depois de forma explícita e com log — nunca como efeito colateral do admin.
"""
