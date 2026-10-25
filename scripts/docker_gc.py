"""Remove recursos Docker de worktrees apagadas sem `wt remove`.

Sem --apply, apenas lista os projetos Compose órfãos.
"""

import argparse
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path

from worktree_env import COMPOSE_PROJECT_PREFIX

PROJECT_LABEL = "com.docker.compose.project"
# (comando de listagem, comando de remoção) por tipo de recurso.
RESOURCES = {
    "containers": (["docker", "ps", "-a"], ["docker", "rm", "-f"]),
    "redes": (["docker", "network", "ls"], ["docker", "network", "rm"]),
    "volumes": (["docker", "volume", "ls"], ["docker", "volume", "rm"]),
}


def parse_worktree_paths(porcelain: str) -> list[Path]:
    return [
        Path(line.removeprefix("worktree "))
        for line in porcelain.splitlines()
        if line.startswith("worktree ")
    ]


def read_project_name(env_text: str) -> str | None:
    for line in env_text.splitlines():
        key, sep, value = line.partition("=")
        if sep and key.strip() == "COMPOSE_PROJECT_NAME":
            return value.strip().strip("\"'")
    return None


def find_orphans(
    docker_projects: Iterable[str], live_projects: Iterable[str]
) -> list[str]:
    live = set(live_projects)
    return sorted(
        {
            project
            for project in docker_projects
            if project.startswith(COMPOSE_PROJECT_PREFIX) and project not in live
        }
    )


def run(command: list[str]) -> list[str]:
    result = subprocess.run(command, capture_output=True, text=True, check=True)
    return result.stdout.split()


def live_projects() -> set[str]:
    porcelain = subprocess.run(
        ["git", "worktree", "list", "--porcelain"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    projects = set()
    for path in parse_worktree_paths(porcelain):
        env = path / ".env"
        if env.is_file() and (name := read_project_name(env.read_text("utf-8"))):
            projects.add(name)
    return projects


def docker_projects() -> set[str]:
    template = f'{{{{.Label "{PROJECT_LABEL}"}}}}'
    return {
        project
        for list_command, _ in RESOURCES.values()
        for project in run(
            [*list_command, "--filter", f"label={PROJECT_LABEL}", "--format", template]
        )
    }


def remove_project(project: str) -> None:
    for kind, (list_command, remove_command) in RESOURCES.items():
        ids = run([*list_command, "-q", "--filter", f"label={PROJECT_LABEL}={project}"])
        if ids:
            run([*remove_command, *ids])
            print(f"  {kind}: {len(ids)} removido(s)")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apply", action="store_true", help="remove os recursos encontrados"
    )
    args = parser.parse_args(argv)

    try:
        orphans = find_orphans(docker_projects(), live_projects())
    except (OSError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Falha ao consultar Docker ou git: {exc}")

    if not orphans:
        print("Nenhum projeto Compose órfão encontrado.")
        return
    for project in orphans:
        print(project)
        if args.apply:
            remove_project(project)
    if not args.apply:
        print("Execute com --apply para remover.")


if __name__ == "__main__":
    main()
