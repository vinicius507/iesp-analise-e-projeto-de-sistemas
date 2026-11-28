from decimal import Decimal

import pytest
from sqlalchemy import create_engine, insert

from aegir_hotel.core.tables import AmenidadesTipo, FotosAcomodacao, TiposAcomodacao

ROUTE = "/api/catalogo/tipos-acomodacao"


@pytest.fixture
def database(client, migrated_database):
    """Write rows after `client` has truncated the tables."""
    engine = create_engine(migrated_database)
    try:
        with engine.connect() as connection:
            yield connection
    finally:
        engine.dispose()


def create_tipo(connection, *, codigo, nome, diaria):
    return connection.scalars(
        insert(TiposAcomodacao)
        .values(
            codigo=codigo,
            nome=nome,
            descricao=f"{nome} de teste.",
            capacidade=2,
            diaria_catalogo=Decimal(diaria),
        )
        .returning(TiposAcomodacao.id)
    ).one()


def test_without_tipos_returns_empty_list(client):
    response = client.get(ROUTE)

    assert response.status_code == 200
    assert response.json() == []


def test_tipos_come_by_diaria_then_by_nome(client, database):
    create_tipo(database, codigo="farol", nome="Suíte Farol", diaria="900.00")
    create_tipo(database, codigo="mar", nome="Quarto Mar", diaria="450.00")
    create_tipo(database, codigo="brisa", nome="Quarto Brisa", diaria="900.00")
    database.commit()

    response = client.get(ROUTE)

    assert response.status_code == 200
    assert [tipo["codigo"] for tipo in response.json()] == ["mar", "brisa", "farol"]


def test_amenidades_with_same_nome_come_by_codigo(client, database):
    tipo_id = create_tipo(database, codigo="duna", nome="Suíte Duna", diaria="1280")
    database.execute(
        insert(AmenidadesTipo),
        [
            {
                "tipo_acomodacao_id": tipo_id,
                "codigo": codigo,
                "nome": "Internet",
                "descricao": "Acesso à internet.",
            }
            for codigo in ("wifi", "cabo")
        ],
    )
    database.commit()

    response = client.get(ROUTE)

    amenidades = response.json()[0]["amenidades"]
    assert [amenidade["codigo"] for amenidade in amenidades] == ["cabo", "wifi"]


def test_without_session_returns_tipo_with_fotos_and_amenidades(client, database):
    tipo_id = create_tipo(database, codigo="duna", nome="Suíte Duna", diaria="1280")
    database.execute(
        insert(FotosAcomodacao),
        [
            {"tipo_acomodacao_id": tipo_id, "url": "/photos/b.webp", "ordem": 1},
            {"tipo_acomodacao_id": tipo_id, "url": "/photos/a.webp", "ordem": 0},
            {"tipo_acomodacao_id": tipo_id, "url": "/photos/c.webp", "ordem": 2},
        ],
    )
    database.execute(
        insert(AmenidadesTipo),
        [
            {
                "tipo_acomodacao_id": tipo_id,
                "codigo": "wifi",
                "nome": "Wi-Fi",
                "descricao": "Internet sem fio.",
            },
            {
                "tipo_acomodacao_id": tipo_id,
                "codigo": "ar-condicionado",
                "nome": "Ar-condicionado",
                "descricao": "Ar-condicionado individual.",
            },
        ],
    )
    database.commit()

    response = client.get(ROUTE)

    assert response.status_code == 200
    assert response.json() == [
        {
            "id": str(tipo_id),
            "codigo": "duna",
            "nome": "Suíte Duna",
            "descricao": "Suíte Duna de teste.",
            "capacidade": 2,
            "diaria_catalogo": "1280.00",
            "fotos": [
                {"url": "/photos/a.webp", "ordem": 0},
                {"url": "/photos/b.webp", "ordem": 1},
                {"url": "/photos/c.webp", "ordem": 2},
            ],
            "amenidades": [
                {
                    "codigo": "ar-condicionado",
                    "nome": "Ar-condicionado",
                    "descricao": "Ar-condicionado individual.",
                },
                {"codigo": "wifi", "nome": "Wi-Fi", "descricao": "Internet sem fio."},
            ],
        }
    ]
