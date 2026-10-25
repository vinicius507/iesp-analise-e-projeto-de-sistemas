from pathlib import Path

import pytest
from docker_gc import find_orphans, parse_worktree_paths, read_project_name


def test_worktrees_do_porcelain():
    porcelain = (
        "worktree /repo\nHEAD abc\nbranch refs/heads/main\n\n"
        "worktree /repo.feat\nHEAD def\nbranch refs/heads/feat\n"
    )
    assert parse_worktree_paths(porcelain) == [Path("/repo"), Path("/repo.feat")]


@pytest.mark.parametrize(
    "text,expected",
    [
        ("COMPOSE_PROJECT_NAME=aegir-wt-x\n", "aegir-wt-x"),
        ('COMPOSE_PROJECT_NAME="aegir-wt-x"\n', "aegir-wt-x"),
        ("# COMPOSE_PROJECT_NAME=aegir-wt-x\nPORT=1\n", None),
    ],
)
def test_nome_do_projeto(text, expected):
    assert read_project_name(text) == expected


def test_orfaos_ignoram_vivos_e_projetos_fora_do_prefixo():
    docker = ["aegir-wt-a", "aegir-wt-b", "analise-e-projeto-de-sistemas", "outro"]
    assert find_orphans(docker, ["aegir-wt-a"]) == ["aegir-wt-b"]
