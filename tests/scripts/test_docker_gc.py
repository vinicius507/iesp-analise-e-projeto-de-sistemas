from pathlib import Path

import pytest
from docker_gc import find_orphans, parse_worktree_paths, read_project_name


def test_worktree_paths_from_porcelain():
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
def test_read_project_name(text, expected):
    assert read_project_name(text) == expected


def test_orphans_skip_live_and_unprefixed_projects():
    docker = ["aegir-wt-a", "aegir-wt-b", "analise-e-projeto-de-sistemas", "outro"]
    assert find_orphans(docker, ["aegir-wt-a"]) == ["aegir-wt-b"]
