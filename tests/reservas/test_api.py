from datetime import timedelta

ROUTE = "/api/reservas"


def request_body(hoje, *, codigo="tipo-teste", inicio=1, noites=4, hospedes=2):
    check_in = hoje + timedelta(days=inicio)
    return {
        "codigo": codigo,
        "data_check_in": check_in.isoformat(),
        "data_check_out": (check_in + timedelta(days=noites)).isoformat(),
        "quantidade_hospedes": hospedes,
    }


def test_cliente_creates_pending_reserva_with_valor_total(
    client, cliente, create_tipo, hoje, numero_acomodacao
):
    create_tipo(numeros=("T-102", "T-101"))
    data = request_body(hoje)

    response = client.post(ROUTE, json=data)

    assert response.status_code == 201
    reserva = response.json()
    assert reserva == {
        "id": reserva["id"],
        "status": "PENDENTE",
        "data_check_in": data["data_check_in"],
        "data_check_out": data["data_check_out"],
        "quantidade_hospedes": 2,
        "diaria_contratada": "1280.00",
        "valor_total": "5120.00",
        "tipo_acomodacao": {
            "codigo": "tipo-teste",
            "nome": "Tipo tipo-teste",
            "foto_url": "/photos/tipo-teste.webp",
        },
    }
    assert numero_acomodacao(reserva["id"]) == "T-101"


def test_only_acomodacao_reserved_in_the_period_returns_409(
    client, cliente, create_tipo, hoje
):
    create_tipo(numeros=("T-101",))
    assert client.post(ROUTE, json=request_body(hoje)).status_code == 201

    response = client.post(ROUTE, json=request_body(hoje, inicio=2, noites=1))

    assert response.status_code == 409
    assert response.json() == {"detail": "Nenhuma acomodação livre no período."}


def test_check_in_on_check_out_day_of_another_reserva_is_created(
    client, cliente, create_tipo, hoje
):
    create_tipo(numeros=("T-101",))
    assert client.post(ROUTE, json=request_body(hoje, noites=2)).status_code == 201

    response = client.post(ROUTE, json=request_body(hoje, inicio=3, noites=2))

    assert response.status_code == 201


def test_occupied_acomodacao_is_skipped_for_the_next_free_one(
    client, cliente, create_tipo, hoje, numero_acomodacao
):
    create_tipo()
    first = client.post(ROUTE, json=request_body(hoje)).json()

    second = client.post(ROUTE, json=request_body(hoje)).json()

    assert numero_acomodacao(first["id"]) == "T-101"
    assert numero_acomodacao(second["id"]) == "T-102"


def test_unknown_codigo_returns_404(client, cliente, create_tipo, hoje):
    create_tipo()

    response = client.post(ROUTE, json=request_body(hoje, codigo="inexistente"))

    assert response.status_code == 404
    assert response.json() == {"detail": "Tipo de acomodação não encontrado."}


def test_check_in_before_today_returns_422(client, cliente, create_tipo, hoje):
    create_tipo()

    response = client.post(ROUTE, json=request_body(hoje, inicio=-1))

    assert response.status_code == 422
    assert response.json()["detail"] == [
        {
            "loc": ["body", "data_check_in"],
            "type": "check_in_passado",
            "msg": "A data de check-in deve ser hoje ou depois.",
        }
    ]


def test_check_in_today_is_accepted(client, cliente, create_tipo, hoje):
    create_tipo()

    assert client.post(ROUTE, json=request_body(hoje, inicio=0)).status_code == 201


def test_check_out_not_after_check_in_returns_422(client, cliente, create_tipo, hoje):
    create_tipo()

    response = client.post(ROUTE, json=request_body(hoje, noites=0))

    assert response.status_code == 422
    assert response.json()["detail"] == [
        {
            "loc": ["body", "data_check_out"],
            "type": "periodo_invalido",
            "msg": "A data de check-out deve ser depois da data de check-in.",
        }
    ]


def test_zero_hospedes_returns_422(client, cliente, create_tipo, hoje):
    create_tipo()

    response = client.post(ROUTE, json=request_body(hoje, hospedes=0))

    assert response.status_code == 422
    assert response.json()["detail"] == [
        {
            "loc": ["body", "quantidade_hospedes"],
            "type": "quantidade_hospedes_invalida",
            "msg": "A quantidade de hóspedes deve ser maior que zero.",
        }
    ]


def test_hospedes_above_capacidade_returns_422(client, cliente, create_tipo, hoje):
    create_tipo(capacidade=2)

    response = client.post(ROUTE, json=request_body(hoje, hospedes=3))

    assert response.status_code == 422
    assert response.json()["detail"] == [
        {
            "loc": ["body", "quantidade_hospedes"],
            "type": "capacidade_excedida",
            "msg": (
                "A quantidade de hóspedes excede a capacidade do tipo de acomodação."
            ),
        }
    ]


def test_without_session_returns_401(client, create_tipo, hoje):
    create_tipo()

    response = client.post(ROUTE, json=request_body(hoje))

    assert response.status_code == 401


def test_recepcionista_returns_403(client, recepcionista, create_tipo, hoje):
    create_tipo()

    response = client.post(ROUTE, json=request_body(hoje))

    assert response.status_code == 403


def test_quantidade_hospedes_must_be_a_json_integer(client, cliente, create_tipo, hoje):
    create_tipo()
    body = request_body(hoje) | {"quantidade_hospedes": "2"}

    response = client.post(ROUTE, json=body)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "quantidade_hospedes"]
