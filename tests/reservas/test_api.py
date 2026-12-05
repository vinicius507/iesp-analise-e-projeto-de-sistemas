from datetime import UTC, date, datetime, timedelta

import pytest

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


def test_check_in_today_follows_the_date_in_milos(client, cliente, create_tipo, clock):
    create_tipo()
    clock.instant = datetime(2027, 1, 15, 23, tzinfo=UTC)
    date_in_bahia = date(2027, 1, 15)
    date_in_milos = date(2027, 1, 16)

    past = client.post(ROUTE, json=request_body(date_in_bahia, inicio=0))
    today = client.post(ROUTE, json=request_body(date_in_milos, inicio=0))

    assert past.status_code == 422
    assert past.json()["detail"][0]["type"] == "check_in_passado"
    assert today.status_code == 201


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


def test_cliente_lists_own_reserva(client, cliente, create_tipo, hoje):
    create_tipo()
    reserva = client.post(ROUTE, json=request_body(hoje)).json()

    response = client.get(ROUTE)

    assert response.status_code == 200
    assert response.json() == {"itens": [reserva], "proximo_cursor": None}


def test_pages_go_from_newest_to_oldest_until_proximo_cursor_is_null(
    client, cliente, create_tipo, hoje
):
    create_tipo()
    ids = [
        client.post(ROUTE, json=request_body(hoje, inicio=inicio)).json()["id"]
        for inicio in (1, 10, 20)
    ]

    first = client.get(ROUTE, params={"tamanho": 2}).json()
    second = client.get(
        ROUTE, params={"tamanho": 2, "cursor": first["proximo_cursor"]}
    ).json()

    assert [reserva["id"] for reserva in first["itens"]] == [ids[2], ids[1]]
    assert first["proximo_cursor"] == ids[1]
    assert [reserva["id"] for reserva in second["itens"]] == [ids[0]]
    assert second["proximo_cursor"] is None


def test_full_last_page_has_null_proximo_cursor(client, cliente, create_tipo, hoje):
    create_tipo()
    for inicio in (1, 10):
        assert (
            client.post(ROUTE, json=request_body(hoje, inicio=inicio)).status_code
            == 201
        )

    response = client.get(ROUTE, params={"tamanho": 2})

    assert len(response.json()["itens"]) == 2
    assert response.json()["proximo_cursor"] is None


def test_reservas_of_another_cliente_are_not_listed(
    client, cliente, outro_cliente, create_tipo, hoje
):
    create_tipo()
    assert client.post(ROUTE, json=request_body(hoje)).status_code == 201
    outro_cliente()
    propria = client.post(ROUTE, json=request_body(hoje)).json()

    response = client.get(ROUTE)

    assert response.json() == {"itens": [propria], "proximo_cursor": None}


def test_cancelled_reserva_is_listed_with_its_status(
    client, cliente, create_tipo, hoje, alterar_status
):
    create_tipo()
    reserva = client.post(ROUTE, json=request_body(hoje)).json()
    alterar_status(reserva["id"], "CANCELADA")

    response = client.get(ROUTE)

    assert response.json()["itens"] == [reserva | {"status": "CANCELADA"}]


@pytest.mark.parametrize(
    ("tamanho", "error_type"),
    [(0, "greater_than_equal"), (51, "less_than_equal")],
)
def test_tamanho_out_of_range_returns_422(client, cliente, tamanho, error_type):
    response = client.get(ROUTE, params={"tamanho": tamanho})

    assert response.status_code == 422
    assert response.json()["detail"] == [
        {"loc": ["query", "tamanho"], "type": error_type, "msg": "Valor inválido."}
    ]


def test_listing_without_session_returns_401(client):
    assert client.get(ROUTE).status_code == 401


def test_listing_as_recepcionista_returns_403(client, recepcionista):
    assert client.get(ROUTE).status_code == 403


def cancel_route(reserva_id):
    return f"{ROUTE}/{reserva_id}/cancelar"


def test_cliente_cancels_pending_reserva(client, cliente, create_tipo, hoje):
    create_tipo()
    reserva = client.post(ROUTE, json=request_body(hoje)).json()

    response = client.post(cancel_route(reserva["id"]))

    assert response.status_code == 200
    assert response.json() == reserva | {"status": "CANCELADA"}
    assert client.get(ROUTE).json()["itens"] == [reserva | {"status": "CANCELADA"}]


def test_cancelling_pending_reserva_without_cobranca_succeeds(
    client, cliente, create_tipo, hoje, cobranca
):
    create_tipo()
    reserva = client.post(ROUTE, json=request_body(hoje)).json()

    response = client.post(cancel_route(reserva["id"]))

    assert response.status_code == 200
    assert cobranca(reserva["id"]) is None


def test_cancelling_pending_reserva_cancels_cobranca_and_pix(
    client, cliente, create_tipo, hoje, gerar_pix, cobranca
):
    create_tipo()
    reserva = client.post(ROUTE, json=request_body(hoje)).json()
    token = gerar_pix(reserva["id"])

    response = client.post(cancel_route(reserva["id"]))

    assert response.status_code == 200
    assert cobranca(reserva["id"]) == {
        "status": "CANCELADA",
        "reembolsada": False,
        "pix": ["CANCELADO"],
    }
    confirmacao = client.post("/api/pagamentos/pix/confirmar", json={"token": token})
    assert confirmacao.status_code == 409
    assert confirmacao.json() == {"detail": "A reserva não está pendente."}


def test_cancelling_unknown_reserva_returns_404(client, cliente):
    response = client.post(cancel_route("0199a3c4-5e6f-7a8b-9c0d-1e2f3a4b5c6d"))

    assert response.status_code == 404
    assert response.json() == {"detail": "Reserva não encontrada."}


def test_cancelling_reserva_of_another_cliente_returns_404(
    client, cliente, outro_cliente, create_tipo, hoje
):
    create_tipo()
    reserva = client.post(ROUTE, json=request_body(hoje)).json()
    outro_cliente()

    response = client.post(cancel_route(reserva["id"]))

    assert response.status_code == 404
    assert response.json() == {"detail": "Reserva não encontrada."}


@pytest.mark.parametrize(
    "status", ["CANCELADA", "CHECK_IN_REALIZADO", "CHECK_OUT_REALIZADO"]
)
def test_cancelling_reserva_in_final_or_used_status_returns_409(
    client, cliente, create_tipo, hoje, alterar_status, status
):
    create_tipo()
    reserva = client.post(ROUTE, json=request_body(hoje)).json()
    alterar_status(reserva["id"], status)

    response = client.post(cancel_route(reserva["id"]))

    assert response.status_code == 409
    assert response.json() == {"detail": "A reserva não pode ser cancelada."}


def test_cancelling_the_same_reserva_twice_returns_409(
    client, cliente, create_tipo, hoje
):
    create_tipo()
    reserva = client.post(ROUTE, json=request_body(hoje)).json()
    assert client.post(cancel_route(reserva["id"])).status_code == 200

    response = client.post(cancel_route(reserva["id"]))

    assert response.status_code == 409
    assert response.json() == {"detail": "A reserva não pode ser cancelada."}


def test_cancelling_confirmed_reserva_after_prazo_returns_409(
    client, cliente, create_tipo, hoje, pagar, cobranca
):
    create_tipo()
    reserva = client.post(ROUTE, json=request_body(hoje, inicio=1)).json()
    pagar(reserva["id"])

    response = client.post(cancel_route(reserva["id"]))

    assert response.status_code == 409
    assert response.json() == {"detail": "Prazo de cancelamento encerrado."}
    assert cobranca(reserva["id"]) == {
        "status": "PAGA",
        "reembolsada": False,
        "pix": ["CONFIRMADO"],
    }


def test_cliente_cancels_confirmed_reserva_before_prazo_with_reembolso(
    client, cliente, create_tipo, hoje, pagar, cobranca
):
    create_tipo()
    reserva = client.post(ROUTE, json=request_body(hoje, inicio=10)).json()
    pagar(reserva["id"])

    response = client.post(cancel_route(reserva["id"]))

    assert response.status_code == 200
    assert response.json() == reserva | {"status": "CANCELADA"}
    assert cobranca(reserva["id"]) == {
        "status": "REEMBOLSADA",
        "reembolsada": True,
        "pix": ["CONFIRMADO"],
    }


def test_cancelled_period_is_reserved_again_in_the_same_acomodacao(
    client, cliente, create_tipo, hoje, numero_acomodacao
):
    create_tipo(numeros=("T-101",))
    reserva = client.post(ROUTE, json=request_body(hoje)).json()
    assert client.post(cancel_route(reserva["id"])).status_code == 200

    response = client.post(ROUTE, json=request_body(hoje))

    assert response.status_code == 201
    assert numero_acomodacao(response.json()["id"]) == "T-101"


def test_cancelling_without_session_returns_401(client):
    response = client.post(cancel_route("0199a3c4-5e6f-7a8b-9c0d-1e2f3a4b5c6d"))

    assert response.status_code == 401


def test_cancelling_as_recepcionista_returns_403(client, recepcionista):
    response = client.post(cancel_route("0199a3c4-5e6f-7a8b-9c0d-1e2f3a4b5c6d"))

    assert response.status_code == 403


PROXIMA_ROUTE = f"{ROUTE}/proxima"


def test_proxima_is_the_nearest_pending_or_confirmed_check_in(
    client, cliente, create_tipo, hoje, alterar_status
):
    create_tipo()
    assert client.post(ROUTE, json=request_body(hoje, inicio=5)).status_code == 201
    confirmada = client.post(ROUTE, json=request_body(hoje, inicio=2)).json()
    alterar_status(confirmada["id"], "CONFIRMADA")

    response = client.get(PROXIMA_ROUTE)

    assert response.status_code == 200
    assert response.json() == confirmada | {"status": "CONFIRMADA"}


def test_proxima_between_pending_is_the_nearest(client, cliente, create_tipo, hoje):
    # The nearest is created in the middle: ordering by id never finds it.
    create_tipo(numeros=("T-101", "T-102", "T-103"))
    assert client.post(ROUTE, json=request_body(hoje, inicio=6)).status_code == 201
    mais_proxima = client.post(ROUTE, json=request_body(hoje, inicio=3)).json()
    assert client.post(ROUTE, json=request_body(hoje, inicio=9)).status_code == 201

    response = client.get(PROXIMA_ROUTE)

    assert response.status_code == 200
    assert response.json() == mais_proxima


def test_proxima_includes_check_in_today(client, cliente, create_tipo, clock):
    # Fixed clock: the day cannot turn between the POST and the GET.
    create_tipo()
    clock.instant = datetime(2027, 1, 15, 12, tzinfo=UTC)
    reserva = client.post(ROUTE, json=request_body(date(2027, 1, 15), inicio=0)).json()

    response = client.get(PROXIMA_ROUTE)

    assert response.json() == reserva


def test_proxima_on_the_same_check_in_is_the_first_created(
    client, cliente, create_tipo, hoje
):
    create_tipo()
    primeira = client.post(ROUTE, json=request_body(hoje)).json()
    assert client.post(ROUTE, json=request_body(hoje)).status_code == 201

    response = client.get(PROXIMA_ROUTE)

    assert response.json() == primeira


@pytest.mark.parametrize(
    "status", ["CANCELADA", "CHECK_IN_REALIZADO", "CHECK_OUT_REALIZADO"]
)
def test_proxima_ignores_cancelled_or_used_reserva(
    client, cliente, create_tipo, hoje, alterar_status, status
):
    create_tipo()
    reserva = client.post(ROUTE, json=request_body(hoje)).json()
    alterar_status(reserva["id"], status)

    response = client.get(PROXIMA_ROUTE)

    assert response.status_code == 204
    assert response.content == b""


def test_proxima_ignores_check_in_before_today(
    client, cliente, create_tipo, hoje, alterar_datas
):
    create_tipo()
    reserva = client.post(ROUTE, json=request_body(hoje)).json()
    alterar_datas(reserva["id"], hoje - timedelta(days=3), hoje - timedelta(days=1))

    response = client.get(PROXIMA_ROUTE)

    assert response.status_code == 204
    assert response.content == b""


def test_proxima_ignores_reserva_of_another_cliente(
    client, cliente, outro_cliente, create_tipo, hoje
):
    create_tipo()
    assert client.post(ROUTE, json=request_body(hoje)).status_code == 201
    outro_cliente()

    response = client.get(PROXIMA_ROUTE)

    assert response.status_code == 204


def test_proxima_without_reservas_returns_204(client, cliente):
    response = client.get(PROXIMA_ROUTE)

    assert response.status_code == 204
    assert response.content == b""


def test_proxima_without_session_returns_401(client):
    assert client.get(PROXIMA_ROUTE).status_code == 401


def test_proxima_as_recepcionista_returns_403(client, recepcionista):
    assert client.get(PROXIMA_ROUTE).status_code == 403


DISPONIBILIDADE = "/api/reservas/disponibilidade"


def consulta(hoje, *, tipo="tipo-teste", inicio=0, dias=4):
    data_inicio = hoje + timedelta(days=inicio)
    return {
        "tipo": tipo,
        "inicio": data_inicio.isoformat(),
        "fim": (data_inicio + timedelta(days=dias)).isoformat(),
    }


def test_disponibilidade_without_session_lists_every_date_until_fim(
    client, create_tipo, hoje
):
    create_tipo()
    params = consulta(hoje, inicio=1, dias=3)

    response = client.get(DISPONIBILIDADE, params=params)

    assert response.status_code == 200
    fim = params["fim"]
    assert response.json() == {
        "tipo": "tipo-teste",
        "inicio": params["inicio"],
        "fim": fim,
        "check_ins": [
            {"data": (hoje + timedelta(days=n)).isoformat(), "check_out_maximo": fim}
            for n in (1, 2, 3)
        ],
    }


def test_disponibilidade_skips_the_nights_of_the_only_acomodacao_reserved(
    client, cliente, create_tipo, hoje
):
    create_tipo(numeros=("T-101",))
    body = request_body(hoje, inicio=2, noites=4)
    assert client.post(ROUTE, json=body).status_code == 201

    response = client.get(DISPONIBILIDADE, params=consulta(hoje, inicio=1, dias=6))

    datas = {c["data"]: c["check_out_maximo"] for c in response.json()["check_ins"]}
    assert datas == {
        (hoje + timedelta(days=1)).isoformat(): body["data_check_in"],
        (hoje + timedelta(days=6)).isoformat(): (hoje + timedelta(days=7)).isoformat(),
    }


def test_disponibilidade_ignores_cancelled_reserva(client, cliente, create_tipo, hoje):
    create_tipo(numeros=("T-101",))
    reserva = client.post(ROUTE, json=request_body(hoje, inicio=0)).json()
    cancelar = client.post(f"{ROUTE}/{reserva['id']}/cancelar")
    assert cancelar.status_code == 200
    params = consulta(hoje, dias=4)

    response = client.get(DISPONIBILIDADE, params=params)

    check_ins = response.json()["check_ins"]
    assert len(check_ins) == 4
    assert {c["check_out_maximo"] for c in check_ins} == {params["fim"]}


def test_reserva_from_a_check_in_until_its_check_out_maximo_is_created(
    client, cliente, create_tipo, hoje
):
    create_tipo(numeros=("T-101",))
    assert client.post(ROUTE, json=request_body(hoje, inicio=3)).status_code == 201
    disponibilidade = client.get(DISPONIBILIDADE, params=consulta(hoje, dias=10))
    [primeiro, *_] = disponibilidade.json()["check_ins"]

    response = client.post(
        ROUTE,
        json={
            "codigo": "tipo-teste",
            "data_check_in": primeiro["data"],
            "data_check_out": primeiro["check_out_maximo"],
            "quantidade_hospedes": 2,
        },
    )

    assert primeiro["check_out_maximo"] == (hoje + timedelta(days=3)).isoformat()
    assert response.status_code == 201


def test_disponibilidade_of_unknown_tipo_returns_404(client, create_tipo, hoje):
    create_tipo()

    response = client.get(DISPONIBILIDADE, params=consulta(hoje, tipo="inexistente"))

    assert response.status_code == 404
    assert response.json() == {"detail": "Tipo de acomodação não encontrado."}


@pytest.mark.parametrize(
    ("inicio", "dias", "loc", "code", "msg"),
    [
        (
            -1,
            4,
            "inicio",
            "check_in_passado",
            "A data de início deve ser hoje ou depois.",
        ),
        (
            0,
            0,
            "fim",
            "periodo_invalido",
            "A data de fim deve ser depois da data de início.",
        ),
        (
            0,
            367,
            "fim",
            "janela_excedida",
            "O período da consulta deve ter até 366 dias.",
        ),
    ],
)
def test_disponibilidade_invalid_period_returns_422(
    client, create_tipo, hoje, inicio, dias, loc, code, msg
):
    create_tipo()

    response = client.get(
        DISPONIBILIDADE, params=consulta(hoje, inicio=inicio, dias=dias)
    )

    assert response.status_code == 422
    assert response.json()["detail"] == [
        {"loc": ["query", loc], "type": code, "msg": msg}
    ]


def test_disponibilidade_accepts_a_period_of_366_days(client, create_tipo, hoje):
    create_tipo()

    response = client.get(DISPONIBILIDADE, params=consulta(hoje, dias=366))

    assert response.status_code == 200
    assert len(response.json()["check_ins"]) == 366
