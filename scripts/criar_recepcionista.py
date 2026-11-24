import argparse
import asyncio
import getpass
import os
import sys
from pathlib import Path

from pydantic import ValidationError
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from aegir_hotel.core.tables import Usuarios
from aegir_hotel.modules.identidade.schemas import CadastroUsuario
from aegir_hotel.modules.identidade.senhas import SenhaService


class AdministrativeArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise ValueError(message)


def database_url() -> str:
    """Read only DATABASE_URL from the environment or the local .env file."""

    value = os.environ.get("DATABASE_URL")
    if value:
        return value

    env_file = Path(".env")
    if env_file.is_file():
        for raw_line in env_file.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue

            key, env_value = line.split("=", 1)
            if key.strip() != "DATABASE_URL":
                continue

            env_value = env_value.strip()
            if (
                len(env_value) >= 2
                and env_value[0] == env_value[-1]
                and env_value[0] in {'"', "'"}
            ):
                env_value = env_value[1:-1]
            if env_value:
                return env_value

    raise RuntimeError("DATABASE_URL não configurada no ambiente nem no arquivo .env.")


async def create_recepcionista(nome: str, email: str, senha: str) -> bool:
    data = CadastroUsuario(nome=nome, email=email, senha=senha)

    senha_hash = await SenhaService().gerar_hash(data.senha)
    url = database_url()
    if not url.startswith("postgresql+psycopg:"):
        raise RuntimeError("DATABASE_URL deve usar o driver postgresql+psycopg.")

    engine = create_async_engine(url, pool_pre_ping=True)
    try:
        async with AsyncSession(engine, expire_on_commit=False) as session:
            statement = (
                insert(Usuarios)
                .values(
                    nome=data.nome,
                    email=str(data.email).lower(),
                    senha_hash=senha_hash,
                    perfil="RECEPCIONISTA",
                )
                .on_conflict_do_nothing(index_elements=[func.lower(Usuarios.email)])
                .returning(Usuarios.id)
            )
            usuario_id = (await session.scalars(statement)).one_or_none()
            await session.commit()
    finally:
        await engine.dispose()

    return usuario_id is not None


def main(argv: list[str] | None = None) -> int:
    parser = AdministrativeArgumentParser(
        description="Criar um recepcionista administrativo no banco."
    )
    parser.add_argument("--nome", required=True, help="Nome do recepcionista.")
    parser.add_argument("--email", required=True, help="E-mail do recepcionista.")

    try:
        args = parser.parse_args(argv)

        senha = getpass.getpass("Senha: ")
        confirmacao = getpass.getpass("Confirme a senha: ")
        if senha != confirmacao:
            raise ValueError("As senhas informadas não correspondem.")

        created = asyncio.run(create_recepcionista(args.nome, args.email, senha))
        if not created:
            raise RuntimeError(
                "Já existe um usuário com este e-mail; nenhum recepcionista foi criado."
            )

        print(f"Recepcionista criado: {args.email.lower()}")
        return 0
    except ValidationError as exc:
        message = "; ".join(error["msg"] for error in exc.errors())
        print(f"Erro: {message}", file=sys.stderr)
        return 1
    except (RuntimeError, ValueError, getpass.GetPassWarning) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
