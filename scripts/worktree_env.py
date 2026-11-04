"""Generate the .env of a worktree created by worktrunk (pre-start hook)."""

import argparse
import secrets
import sys
from pathlib import Path

COMPOSE_PROJECT_PREFIX = "aegir-wt-"


def render(
    *,
    port: int,
    db_port: int,
    smtp_port: int,
    mail_ui_port: int,
    db_name: str,
    db_password: str,
    jwt_secret: str,
) -> str:
    database_url = (
        f"postgresql+psycopg://{db_name}:{db_password}@localhost:{db_port}/{db_name}"
    )
    return f"""\
# Gerado por scripts/worktree_env.py. Nunca versione .env.
COMPOSE_PROJECT_NAME={COMPOSE_PROJECT_PREFIX}{db_name}
PORT={port}
POSTGRES_PORT={db_port}
POSTGRES_USER={db_name}
POSTGRES_PASSWORD={db_password}
POSTGRES_DB={db_name}
DATABASE_URL={database_url}
JWT_SECRET={jwt_secret}
AUTH_ORIGIN=http://localhost:{port}
AUTH_ALLOW_LOCAL_HTTP=true
SMTP_PORT={smtp_port}
MAILPIT_UI_PORT={mail_ui_port}
"""


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--db-port", type=int, required=True)
    parser.add_argument("--smtp-port", type=int, required=True)
    parser.add_argument("--mail-ui-port", type=int, required=True)
    parser.add_argument("--db-name", required=True)
    parser.add_argument("--output", type=Path, default=Path(".env"))
    args = parser.parse_args(argv)

    # Regenerating would change the password of an already initialized volume.
    if args.output.exists():
        print(f"{args.output} already exists; left unchanged.", file=sys.stderr)
        return
    args.output.write_text(
        render(
            port=args.port,
            db_port=args.db_port,
            smtp_port=args.smtp_port,
            mail_ui_port=args.mail_ui_port,
            db_name=args.db_name,
            db_password=secrets.token_urlsafe(24),
            jwt_secret=secrets.token_urlsafe(48),
        ),
        encoding="utf-8",
    )
    args.output.chmod(0o600)


if __name__ == "__main__":
    main()
