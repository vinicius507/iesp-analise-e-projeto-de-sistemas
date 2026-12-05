"""OpenAPI examples of the reservas routes."""

RESERVA_EXAMPLE = {
    "id": "0199a3c4-5e6f-7a8b-9c0d-1e2f3a4b5c6d",
    "status": "PENDENTE",
    "data_check_in": "2026-12-20",
    "data_check_out": "2026-12-24",
    "quantidade_hospedes": 2,
    "diaria_contratada": "8700.00",
    "valor_total": "34800.00",
    "tipo_acomodacao": {
        "codigo": "suite-falesia",
        "nome": "Suíte Falésia",
        "foto_url": "/photos/suite-cliff.webp",
    },
}

DISPONIBILIDADE_EXAMPLE = {
    "tipo": "suite-falesia",
    "inicio": "2026-12-10",
    "fim": "2027-03-10",
    "check_ins": [
        {"data": "2026-12-10", "check_out_maximo": "2026-12-14"},
        {"data": "2026-12-11", "check_out_maximo": "2026-12-14"},
    ],
}
