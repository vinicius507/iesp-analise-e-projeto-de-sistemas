from datetime import date, timedelta
from uuid import UUID

import pytest
from sqlalchemy import insert, text

from aegir_hotel.core.tables import ImagensProntas
from aegir_hotel.modules.identidade.service import IdentidadeService
from aegir_hotel.modules.reservas.domain import format_date

ROUTE = "/api/conta/excluir"
RESERVAS_ROUTE = "/api/reservas"
SENHA = "Senha-de-teste1"
DESPEDIDA = "Conta excluída no Aegir Hotel"
SENHA_INCORRETA = {"detail": "Senha atual incorreta."}
NAO_AUTENTICADO = {"detail": "Autenticação inválida."}
NOVO_EMAIL = "ana.lima@example.com"
PRAZO_ENCERRADO = (
    "O prazo de cancelamento dessa reserva já terminou. "
    "A exclusão da conta é possível a partir do dia seguinte ao check-in."
)


def excluir(client, senha=SENHA, **kwargs):
    return client.post(ROUTE, json={"senha_atual": senha}, **kwargs)


def estadia(reserva):
    check_in = format_date(date.fromisoformat(reserva["data_check_in"]))
    check_out = format_date(date.fromisoformat(reserva["data_check_out"]))
    return f"Tipo tipo-teste, {check_in} a {check_out}"


def despedidas(emails):
    return [email for email in emails if email.subject == DESPEDIDA]


def test_exclusao_removes_the_session_and_frees_the_email(client, cliente):
    response = excluir(client)

    assert response.status_code == 204
    assert client.cookies.get("access_token") is None
    assert client.cookies.get("refresh_token") is None
    cadastro = {"nome": "Ana Souza", "email": cliente["email"], "senha": "Outra-senha1"}
    novo = client.post("/api/auth/register", json=cadastro)
    assert novo.status_code == 201
    assert novo.json()["id"] != cliente["id"]


def test_new_account_with_the_same_email_starts_without_reservas(
    client, cliente, create_tipo, reservar
):
    create_tipo()
    reservar()
    assert excluir(client).status_code == 204

    cadastro = {"nome": "Ana Souza", "email": cliente["email"], "senha": "Outra-senha1"}
    assert client.post("/api/auth/register", json=cadastro).status_code == 201
    assert client.post("/api/auth/login", json=cadastro).status_code == 204
    assert client.get(RESERVAS_ROUTE).json()["itens"] == []


def test_exclusao_with_wrong_senha_atual_is_forbidden_and_changes_nothing(
    client, cliente, emails
):
    response = excluir(client, senha="Senha-errada1")

    assert response.status_code == 403
    assert response.json() == SENHA_INCORRETA
    assert despedidas(emails) == []
    client.cookies.clear()
    login = {"email": cliente["email"], "senha": SENHA}
    assert client.post("/api/auth/login", json=login).status_code == 204


@pytest.mark.parametrize("senha_atual", ["x", "x" * 128])
def test_exclusao_checks_senha_atual_at_its_limits(client, cliente, senha_atual):
    assert excluir(client, senha=senha_atual).json() == SENHA_INCORRETA


@pytest.mark.parametrize(
    "body",
    [{}, {"senha_atual": ""}, {"senha_atual": "x" * 129}, {"senha_atual": None}],
)
def test_exclusao_rejects_invalid_input(client, cliente, body):
    assert client.post(ROUTE, json=body).status_code == 422


def test_exclusao_requires_json(client, cliente):
    response = client.post(
        ROUTE,
        content=f'{{"senha_atual": "{SENHA}"}}',
        headers={"Content-Type": "text/plain"},
    )

    assert response.status_code == 415


def test_exclusao_without_session_returns_401(client):
    response = excluir(client)

    assert response.status_code == 401
    assert response.json() == NAO_AUTENTICADO


@pytest.fixture
def access_excluido(client, cliente, create_tipo, reservar):
    """The access cookie of a conta excluída, still valid, and a reserva of it."""

    create_tipo()
    reserva = reservar()
    access = client.cookies["access_token"]
    assert excluir(client).status_code == 204
    return {"Cookie": f"access_token={access}"}, reserva


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("PATCH", "/api/auth/me", {"nome": "Ana Souza"}),
        (
            "POST",
            "/api/auth/change-password",
            {"senha_atual": SENHA, "senha_nova": "Nova-senha-forte1"},
        ),
        (
            "POST",
            "/api/auth/change-email",
            {"email": "bia@example.com", "senha_atual": SENHA},
        ),
        ("PATCH", "/api/aparencia", {"frase": "De volta a Milos."}),
        ("PATCH", "/api/preferencias", {"tema": "dark"}),
        ("POST", RESERVAS_ROUTE, None),
        ("POST", RESERVAS_ROUTE + "/{reserva}/cancelar", None),
        ("POST", RESERVAS_ROUTE + "/{reserva}/pix", None),
        ("POST", ROUTE, {"senha_atual": SENHA}),
    ],
)
def test_writes_with_the_access_of_a_conta_excluida_return_401(
    client, access_excluido, solicitacao, read_sql, method, path, body
):
    headers, reserva = access_excluido
    if body is None and path == RESERVAS_ROUTE:
        body = solicitacao(inicio=20)

    response = client.request(
        method, path.format(reserva=reserva["id"]), json=body, headers=headers
    )

    assert response.status_code == 401
    assert response.json() == NAO_AUTENTICADO
    assert read_sql("SELECT count(*) FROM aparencias") == [(0,)]
    assert read_sql("SELECT count(*) FROM preferencias") == [(0,)]
    assert read_sql("SELECT count(*) FROM alteracoes_email") == [(0,)]
    assert read_sql("SELECT count(*) FROM reservas") == [(1,)]


def test_upload_with_the_access_of_a_conta_excluida_returns_401(
    client, access_excluido
):
    headers, _ = access_excluido

    response = client.put(
        "/api/aparencia/avatar",
        content=b"not read",
        headers=headers | {"Content-Type": "image/png"},
    )

    assert response.status_code == 401


def test_conta_excluida_cannot_authenticate_or_renew(client, cliente):
    refresh = client.cookies["refresh_token"]
    assert excluir(client).status_code == 204

    login = {"email": cliente["email"], "senha": SENHA}
    assert client.post("/api/auth/login", json=login).status_code == 401
    response = client.post(
        "/api/auth/refresh", headers={"Cookie": f"refresh_token={refresh}"}
    )
    assert response.status_code == 401


def test_recuperacao_of_a_conta_excluida_answers_the_same_and_sends_nothing(
    client, cliente, emails
):
    assert excluir(client).status_code == 204
    emails.clear()

    body = {"email": cliente["email"]}
    assert client.post("/api/auth/forgot-password", json=body).status_code == 204
    assert emails == []


def test_confirmacao_de_email_opened_before_the_exclusao_is_rejected(
    client, cliente, emails
):
    body = {"email": "bia-exclusao@example.com", "senha_atual": SENHA}
    assert client.post("/api/auth/change-email", json=body).status_code == 204
    [confirmacao] = [e for e in emails if e.to == "bia-exclusao@example.com"]
    token = confirmacao.body.split("#token=")[1].split()[0]
    assert excluir(client).status_code == 204

    response = client.post("/api/auth/confirm-email", json={"token": token})

    assert response.status_code == 400


def test_exclusao_keeps_identity_and_history_and_deletes_the_rest(
    client, cliente, create_tipo, reservar, gerar_pix, database, read_sql
):
    database.execute(insert(ImagensProntas).values(tipo="AVATAR", codigo="serpent"))
    database.commit()
    aparencia = {"avatar": "serpent", "frase": "De volta a Milos."}
    assert client.patch("/api/aparencia", json=aparencia).status_code == 200
    assert client.patch("/api/preferencias", json={"tema": "dark"}).status_code == 200
    body = {"email": cliente["email"]}
    assert client.post("/api/auth/forgot-password", json=body).status_code == 204
    body = {"email": "bia-historico@example.com", "senha_atual": SENHA}
    assert client.post("/api/auth/change-email", json=body).status_code == 204
    create_tipo()
    reserva = reservar()
    gerar_pix(reserva["id"])
    [(senha_hash,)] = read_sql("SELECT senha_hash FROM usuarios")

    assert excluir(client).status_code == 204

    [usuario] = read_sql(
        "SELECT id, nome, email, senha_hash, excluido_em IS NOT NULL FROM usuarios"
    )
    assert usuario[:3] == (UUID(cliente["id"]), "Ana Souza", cliente["email"])
    assert usuario[3] != senha_hash
    assert usuario[3].startswith("$argon2")
    assert usuario[4] is True
    for table, count in [
        ("aparencias", 0),
        ("imagens_aparencia", 0),
        ("preferencias", 0),
        ("recuperacoes_senha", 0),
        ("alteracoes_email", 0),
        ("reservas", 1),
        ("cobrancas", 1),
        ("pagamentos_pix", 1),
        ("eventos_auditoria", 2),
    ]:
        assert read_sql(f"SELECT count(*) FROM {table}") == [(count,)], table


def test_pending_reservas_are_cancelled_and_free_their_period(
    client,
    cliente,
    outro_cliente,
    create_tipo,
    reservar,
    gerar_pix,
    database,
    cobranca,
    status_reserva,
    emails,
):
    create_tipo(numeros=("T-101", "T-102", "T-103"))
    com_pix = reservar()
    sem_cobranca = reservar()
    com_pix_vencido = reservar()
    token = gerar_pix(com_pix["id"])
    gerar_pix(com_pix_vencido["id"])
    database.execute(
        text(
            "UPDATE pagamentos_pix SET expira_em = now() - interval '1 minute'"
            " WHERE cobranca_id IN (SELECT id FROM cobrancas WHERE reserva_id = :id)"
        ),
        {"id": com_pix_vencido["id"]},
    )
    database.commit()

    assert excluir(client).status_code == 204

    for reserva in (com_pix, sem_cobranca, com_pix_vencido):
        assert status_reserva(reserva["id"]) == "CANCELADA"
    assert cobranca(com_pix["id"]) == {"status": "CANCELADA", "pix": ["CANCELADO"]}
    assert cobranca(sem_cobranca["id"]) is None
    assert cobranca(com_pix_vencido["id"]) == {
        "status": "CANCELADA",
        "pix": ["CANCELADO"],
    }
    emails.clear()
    confirmacao = client.post("/api/pagamentos/pix/confirmar", json={"token": token})
    assert confirmacao.status_code == 409
    assert confirmacao.json() == {"detail": "A reserva não está pendente."}
    assert emails == []
    outro_cliente()
    for _ in range(3):
        assert reservar()["status"] == "PENDENTE"


def test_cancellation_is_audited_with_the_usuario_as_ator(
    client, cliente, create_tipo, reservar, eventos_auditoria
):
    create_tipo()
    reserva = reservar()

    assert excluir(client).status_code == 204

    ator = UUID(cliente["id"])
    assert eventos_auditoria(reserva["id"]) == [("CRIADA", ator), ("CANCELADA", ator)]


def test_one_paid_reserva_por_vir_returns_409(
    client, cliente, create_tipo, reservar, pagar
):
    create_tipo()
    reserva = reservar(inicio=10)
    pagar(reserva["id"])

    response = excluir(client)

    assert response.status_code == 409
    assert response.json() == {
        "detail": (
            f"Você tem 1 reserva paga por vir: {estadia(reserva)}. "
            "Cancele-a antes de excluir a conta."
        )
    }


def test_many_paid_reservas_por_vir_return_409_with_the_nearest(
    client, cliente, create_tipo, reservar, pagar
):
    create_tipo()
    reservas = [reservar(inicio=inicio) for inicio in (30, 10, 20)]
    for reserva in reservas:
        pagar(reserva["id"])

    response = excluir(client)

    assert response.status_code == 409
    assert response.json() == {
        "detail": (
            "Você tem 3 reservas pagas por vir. "
            f"A mais próxima: {estadia(reservas[1])}. "
            "Cancele-as antes de excluir a conta."
        )
    }


@pytest.mark.parametrize("inicio", [0, 1])
def test_paid_reserva_after_its_prazo_de_cancelamento_returns_409(
    client, cliente, create_tipo, reservar, pagar, inicio
):
    create_tipo()
    reserva = reservar(inicio=inicio)
    pagar(reserva["id"])

    response = excluir(client)

    assert response.status_code == 409
    assert response.json() == {
        "detail": (
            f"Você tem 1 reserva paga por vir: {estadia(reserva)}. {PRAZO_ENCERRADO}"
        )
    }


def test_many_paid_reservas_after_the_prazo_of_the_nearest_return_409(
    client, cliente, create_tipo, reservar, pagar
):
    create_tipo()
    proxima, seguinte = reservar(inicio=1), reservar(inicio=20)
    for reserva in (proxima, seguinte):
        pagar(reserva["id"])

    response = excluir(client)

    assert response.status_code == 409
    assert response.json() == {
        "detail": (
            "Você tem 2 reservas pagas por vir. "
            f"A mais próxima: {estadia(proxima)}. "
            f"{PRAZO_ENCERRADO}"
        )
    }


def test_cancelled_past_and_ongoing_reservas_do_not_block(
    client,
    cliente,
    create_tipo,
    reservar,
    pagar,
    alterar_datas,
    hoje,
    status_reserva,
):
    create_tipo(numeros=("T-101", "T-102", "T-103"))
    cancelada, passada, em_curso = reservar(), reservar(), reservar()
    for reserva in (cancelada, passada, em_curso):
        pagar(reserva["id"])
    cancelar = client.post(f"{RESERVAS_ROUTE}/{cancelada['id']}/cancelar")
    assert cancelar.status_code == 200
    alterar_datas(passada["id"], hoje - timedelta(days=5), hoje - timedelta(days=3))
    alterar_datas(em_curso["id"], hoje - timedelta(days=1), hoje + timedelta(days=1))

    assert excluir(client).status_code == 204

    assert status_reserva(passada["id"]) == "CONFIRMADA"
    assert status_reserva(em_curso["id"]) == "CONFIRMADA"


def test_pending_with_a_paid_reserva_por_vir_returns_409_and_cancels_nothing(
    client, cliente, create_tipo, reservar, pagar, status_reserva, emails
):
    create_tipo()
    paga, pendente = reservar(inicio=10), reservar(inicio=20)
    pagar(paga["id"])
    emails.clear()

    assert excluir(client).status_code == 409
    assert status_reserva(pendente["id"]) == "PENDENTE"
    assert emails == []

    cancelar = client.post(f"{RESERVAS_ROUTE}/{paga['id']}/cancelar")
    assert cancelar.status_code == 200
    assert excluir(client).status_code == 204
    assert status_reserva(pendente["id"]) == "CANCELADA"


def test_despedida_cites_the_cancelled_reservas(
    client, cliente, create_tipo, reservar, emails
):
    create_tipo()
    primeira, segunda = reservar(inicio=20), reservar(inicio=10)

    assert excluir(client).status_code == 204

    [despedida] = despedidas(emails)
    assert despedida.to == cliente["email"]
    assert "Olá, Ana Souza." in despedida.body
    assert f"- {estadia(segunda)}\n- {estadia(primeira)}\n" in despedida.body


def test_despedida_without_pending_reservas_has_no_list(client, cliente, emails):
    assert excluir(client).status_code == 204

    [despedida] = despedidas(emails)
    assert "canceladas" not in despedida.body
    assert "- " not in despedida.body
    assert (
        "Não é mais possível entrar no site com este e-mail e esta senha."
        in despedida.body
    )
    assert "O hotel mantém o nome, o e-mail e o histórico das reservas." in (
        despedida.body
    )


def test_despedida_goes_to_the_email_and_nome_read_under_the_lock(
    client, cliente, database, emails, monkeypatch
):
    gerar_senha_descartada = IdentidadeService.gerar_senha_descartada

    async def troca_entre_a_conferencia_e_a_trava(self):
        # A troca de e-mail and of nome commit after `conferir_senha` read the
        # usuário and before the exclusão locks it.
        database.execute(
            text("UPDATE usuarios SET email = :email, nome = :nome WHERE id = :id"),
            {"email": NOVO_EMAIL, "nome": "Ana Lima", "id": cliente["id"]},
        )
        database.commit()
        return await gerar_senha_descartada(self)

    monkeypatch.setattr(
        IdentidadeService, "gerar_senha_descartada", troca_entre_a_conferencia_e_a_trava
    )

    assert excluir(client).status_code == 204

    [despedida] = despedidas(emails)
    assert despedida.to == NOVO_EMAIL
    assert "Olá, Ana Lima." in despedida.body
