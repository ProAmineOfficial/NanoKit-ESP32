# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Self-tests of the repository tree written by tools/update_repository_index.py.

The tree describes the repository, not one computer. A build folder, an ignored `secrets.h`, the generated
`docs/circuit-studio/code/` or a folder left behind by a rename must not appear in it, or the generated files
would differ from one PC to the next and from GitHub.
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import update_repository_index as uri  # noqa: E402

ROOT = uri.ROOT


def git(folder: Path, *arguments: str) -> None:
    subprocess.run(["git", "-C", str(folder), *arguments], check=True, capture_output=True)


def write(path: Path, text: str = "x\n") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def checkout(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    write(repo / ".gitignore", ".pio/\nsecrets.h\ndocs/circuit-studio/code/\n")
    write(repo / "README.md")
    write(repo / "examples" / "blink" / "src" / "main.cpp")
    write(repo / "docs" / "circuit-studio" / "index.html")
    git(repo, "add", "-A")
    return repo


def test_the_tree_lists_what_git_tracks_or_would_add(tmp_path):
    repo = checkout(tmp_path)
    write(repo / "examples" / "blink" / "docs" / "Wiring.md")                       # new, not added yet: belongs to the next commit
    write(repo / "examples" / "blink" / "src" / "secrets.h")                        # ignored
    write(repo / "examples" / "blink" / ".pio" / "build" / "firmware.bin")          # build folder
    write(repo / "docs" / "circuit-studio" / "code" / "examples" / "blink" / "code.json")   # generated, ignored
    write(repo / "former_examples" / "blink" / ".pio" / "build" / "firmware.bin")   # left behind by a rename
    (repo / "empty_folder").mkdir()
    tree = uri.build_tree(repo)
    assert tree.split("\n")[1:] == [
        "|-- docs/",
        "|   `-- circuit-studio/",
        "|       `-- index.html",
        "|-- examples/",
        "|   `-- blink/",
        "|       |-- docs/",
        "|       |   `-- Wiring.md",
        "|       `-- src/",
        "|           `-- main.cpp",
        "|-- .gitignore",
        "`-- README.md",
    ]


def test_a_file_removed_from_the_disk_leaves_the_tree_before_it_is_staged(tmp_path):
    repo = checkout(tmp_path)
    (repo / "examples" / "blink" / "src" / "main.cpp").unlink()
    assert "main.cpp" not in uri.build_tree(repo) and "examples/" not in uri.build_tree(repo)


def test_a_folder_that_is_not_a_checkout_is_described_from_the_disk(tmp_path):
    folder = tmp_path / "plain"
    write(folder / "b" / "two.txt")
    write(folder / "a.txt")
    write(folder / ".pio" / "x.bin")
    files = uri.repository_files(folder)
    tree = uri.build_tree(folder) if files is None else uri.build_tree(folder, None)
    if files is None:                                   # no Git above the temporary folder: the usual case
        assert tree.split("\n")[1:] == ["|-- b/", "|   `-- two.txt", "`-- a.txt"]


def test_the_committed_tree_names_no_generated_or_local_folder():
    tree = (ROOT / "REPOSITORY_TREE.md").read_text(encoding="utf-8")
    for local in ("code.json", ".pio", "secrets.h", "__pycache__"):
        assert local not in tree, local
    assert "|   |   |-- coverage.md" in tree, "the coverage table is a repository file"


def test_direct_folders_are_counted_from_the_repository():
    folders = uri.direct_folders("docs")
    assert "circuit-studio" in folders and "firmware" not in folders
