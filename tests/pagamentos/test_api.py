from datetime import timedelta
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import pytest
from sqlalchemy import text

CONFIRMAR = "/api/pagamentos/pix/confirmar"
EXPIRADO = {"detail": "O pagamento PIX expirou. Gere um novo QR code."}
NAO_PENDENTE = {"detail": "A reserva não está pendente."}


def gerar(reserva_id):
    return f"/api/reservas/{reserva_id}/pix"


def token_of(link):
    return parse_qs(urlsplit(link).query)["token"][0]


@pytest.fixture
def reserva(client, cliente, create_tipo, hoje):
    create_tipo()
    check_in = hoje + timedelta(days=1)
    response = client.post(
        "/api/reservas",
        json={
            "codigo": "tipo-teste",
            "data_check_in": check_in.isoformat(),
            "data_check_out": (check_in + timedelta(days=4)).isoformat(),
            "quantidade_hospedes": 2,
        },
    )
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def pix(client, reserva):
    response = client.post(gerar(reserva["id"]))
    assert response.status_code == 200
    return response.json()


@pytest.fixture
def expirar(database):
    """Move the expiry of the PIX of a token to the past, directly in the database."""

    def write(token):
        database.execute(
            text(
                "UPDATE pagamentos_pix SET expira_em = now() - interval '1 minute'"
                " WHERE txid = :txid"
            ),
            {"txid": token},
        )
        database.commit()

    return write


@pytest.fixture
def cancelar_pix(database):
    """Cancel the PIX of a token directly in the database, keeping the reserva."""

    def write(token):
        database.execute(
            text("UPDATE pagamentos_pix SET status = 'CANCELADO' WHERE txid = :txid"),
            {"txid": token},
        )
        database.commit()

    return write


@pytest.fixture
def pagamento(database):
    """The stored status of the cobrança and of the PIX of a token."""

    def read(token):
        row = database.execute(
            text(
                "SELECT c.status, c.paga_em IS NOT NULL, p.status,"
                " p.confirmado_em IS NOT NULL, p.end_to_end_id IS NOT NULL"
                " FROM pagamentos_pix p JOIN cobrancas c ON c.id = p.cobranca_id"
                " WHERE p.txid = :txid"
            ),
            {"txid": token},
        ).one()
        database.commit()
        return tuple(row)

    return read


@pytest.fixture
def eventos(database):
    """The audit events of a reserva, oldest first, as (ação, ator)."""

    def read(reserva_id):
        rows = database.execute(
            text(
                "SELECT r.acao, e.ator_usuario_id FROM eventos_auditoria_reserva r"
                " JOIN eventos_auditoria e ON e.id = r.evento_auditoria_id"
                " WHERE r.reserva_id = :id ORDER BY e.id"
            ),
            {"id": reserva_id},
        ).all()
        database.commit()
        return [tuple(row) for row in rows]

    return read


def test_gerar_returns_link_qr_code_and_valor_total(client, reserva, pix):
    assert set(pix) == {"link", "qr_code", "valor", "expira_em"}
    assert pix["link"].startswith("http://localhost:8000/pix?token=")
    assert len(token_of(pix["link"])) >= 43
    assert pix["qr_code"].startswith("data:image/svg+xml;charset=utf-8,")
    assert pix["valor"] == "5120.00"


def test_gerar_twice_returns_the_same_link(client, reserva, pix):
    response = client.post(gerar(reserva["id"]))

    assert response.status_code == 200
    assert response.json()["link"] == pix["link"]


def test_gerar_after_expiry_returns_a_new_link(client, reserva, pix, expirar):
    expirar(token_of(pix["link"]))

    response = client.post(gerar(reserva["id"]))

    assert response.status_code == 200
    assert response.json()["link"] != pix["link"]


def test_gerar_without_session_returns_401(client, reserva):
    client.cookies.clear()

    assert client.post(gerar(reserva["id"])).status_code == 401


def test_gerar_for_reserva_of_another_cliente_returns_404(
    client, reserva, outro_cliente
):
    outro_cliente()

    response = client.post(gerar(reserva["id"]))

    assert response.status_code == 404
    assert response.json() == {"detail": "Reserva não encontrada."}


def test_gerar_for_unknown_reserva_returns_404(client, cliente):
    assert client.post(gerar(uuid4())).status_code == 404


def test_gerar_for_cancelled_reserva_returns_409(client, reserva, alterar_status):
    alterar_status(reserva["id"], "CANCELADA")

    response = client.post(gerar(reserva["id"]))

    assert response.status_code == 409
    assert response.json() == NAO_PENDENTE


def test_confirmar_without_session_confirms_the_reserva(
    client, reserva, pix, pagamento, eventos
):
    token = token_of(pix["link"])
    client.cookies.clear()

    response = client.post(CONFIRMAR, json={"token": token})

    assert response.status_code == 200
    assert response.json() == reserva | {"status": "CONFIRMADA"}
    assert pagamento(token) == ("PAGA", True, "CONFIRMADO", True, True)
    assert eventos(reserva["id"])[-1] == ("CONFIRMADA", None)


def test_confirmar_sends_the_reserva_to_the_cliente_by_email(
    client, cliente, reserva, pix, emails, hoje
):
    token = token_of(pix["link"])
    check_in = hoje + timedelta(days=1)
    check_out = check_in + timedelta(days=4)
    prazo = check_in - timedelta(days=3)

    assert client.post(CONFIRMAR, json={"token": token}).status_code == 200

    [email] = emails
    assert email.to == cliente["email"]
    assert email.subject == "Reserva confirmada no Aegir Hotel"
    assert "Ana Souza" in email.body
    assert "Tipo tipo-teste" in email.body
    assert f"Check-in: {check_in:%d/%m/%Y}" in email.body
    assert f"Check-out: {check_out:%d/%m/%Y}" in email.body
    assert "Hóspedes: 2" in email.body
    assert "Valor total: R$ 5.120,00" in email.body
    assert f"a partir das 15:00 de {check_in:%d/%m/%Y}" in email.body
    assert f"até as 15:00 de {prazo:%d/%m/%Y}" in email.body
    assert token not in email.body
    assert "http" not in email.body


def test_confirmar_unknown_token_sends_no_email(client, reserva, pix, emails):
    assert client.post(CONFIRMAR, json={"token": "desconhecido"}).status_code == 404

    assert emails == []


def test_confirmar_used_token_sends_no_second_email(client, reserva, pix, emails):
    token = token_of(pix["link"])
    assert client.post(CONFIRMAR, json={"token": token}).status_code == 200

    assert client.post(CONFIRMAR, json={"token": token}).status_code == 409

    assert len(emails) == 1


def test_confirmed_reserva_is_listed_as_confirmada(client, reserva, pix):
    client.post(CONFIRMAR, json={"token": token_of(pix["link"])})

    [listed] = client.get("/api/reservas").json()["itens"]

    assert listed["status"] == "CONFIRMADA"


def test_confirmar_unknown_token_returns_404(client):
    response = client.post(CONFIRMAR, json={"token": "desconhecido"})

    assert response.status_code == 404
    assert response.json() == {"detail": "Pagamento PIX não encontrado."}


def test_confirmar_used_token_returns_409(client, reserva, pix):
    token = token_of(pix["link"])
    assert client.post(CONFIRMAR, json={"token": token}).status_code == 200

    response = client.post(CONFIRMAR, json={"token": token})

    assert response.status_code == 409
    assert response.json() == NAO_PENDENTE


def test_confirmar_expired_token_returns_409(
    client, reserva, pix, expirar, pagamento, eventos
):
    token = token_of(pix["link"])
    expirar(token)

    response = client.post(CONFIRMAR, json={"token": token})

    assert response.status_code == 409
    assert response.json() == EXPIRADO
    assert pagamento(token) == ("AGUARDANDO", False, "PENDENTE", False, False)
    assert [acao for acao, _ in eventos(reserva["id"])] == ["CRIADA"]


def test_confirmar_token_replaced_by_a_new_pix_returns_409(
    client, reserva, pix, expirar
):
    antigo = token_of(pix["link"])
    expirar(antigo)
    novo = client.post(gerar(reserva["id"])).json()

    response = client.post(CONFIRMAR, json={"token": antigo})

    assert response.status_code == 409
    assert response.json() == EXPIRADO
    assert token_of(novo["link"]) != antigo


def test_confirmar_for_cancelled_reserva_returns_409(
    client, reserva, pix, alterar_status, pagamento
):
    token = token_of(pix["link"])
    alterar_status(reserva["id"], "CANCELADA")

    response = client.post(CONFIRMAR, json={"token": token})

    assert response.status_code == 409
    assert response.json() == NAO_PENDENTE
    assert pagamento(token) == ("AGUARDANDO", False, "PENDENTE", False, False)


def test_confirmar_cancelled_pix_of_pending_reserva_returns_409(
    client, reserva, pix, cancelar_pix, pagamento, eventos
):
    token = token_of(pix["link"])
    cancelar_pix(token)

    response = client.post(CONFIRMAR, json={"token": token})

    assert response.status_code == 409
    assert response.json() == NAO_PENDENTE
    assert pagamento(token) == ("AGUARDANDO", False, "CANCELADO", False, False)
    assert [acao for acao, _ in eventos(reserva["id"])] == ["CRIADA"]


def test_confirmar_requires_json(client):
    response = client.post(CONFIRMAR, content="token=x")

    assert response.status_code == 415
