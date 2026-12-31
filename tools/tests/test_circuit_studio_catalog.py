# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""The project list of Circuit Studio cannot become empty through a renamed directory or a mixed deployment.

On 2026-12-29 the four catalog directories were renamed. A browser that still held the previous page received
the new project data; the page compared paths with directory names of its own and showed "No project matches".
These tests keep that fault reproducible as a fixture, and prove the three things that replace it:

    docs/circuit-studio/catalog.js   lists projects by category id, in any combination of old and new data
    registry/catalog.yaml            is the one place that knows the directories and their former names
    tools/site_release.py            publishes every deployment as one coherent release

catalog.js is plain functions over plain data, so it runs here under Node (skipped when Node is not installed).
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
STUDIO = ROOT / "docs" / "circuit-studio"
sys.path.insert(0, str(ROOT / "tools"))

import site_release  # noqa: E402

CATALOG = yaml.safe_load((ROOT / "registry" / "catalog.yaml").read_text(encoding="utf-8"))["categories"]
NODE = shutil.which("node")


def run_js(expression: str, *values) -> object:
    """Evaluates `expression` with catalog.js loaded as `catalog` and the JSON values as `args`."""
    if not NODE:
        pytest.skip("Node is not installed")
    program = (
        f"const catalog = require({json.dumps(str(STUDIO / 'catalog.js'))});\n"
        f"const args = {json.dumps(list(values))};\n"
        "let result; try { result = { value: (" + expression + ") }; }\n"
        "catch (error) { result = { error: error.kind || error.name, message: error.message }; }\n"
        "process.stdout.write(JSON.stringify(result));\n"
    )
    done = subprocess.run([NODE, "-e", program], capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def current_data() -> dict:
    return json.loads((STUDIO / "studio-data.json").read_text(encoding="utf-8"))


def data_before_the_rename() -> dict:
    """The data file as the site published it before 2026-12-29: former directory names, no categories, no ids."""
    former = {category["folder"]: category["former_folders"][0] for category in CATALOG}
    data = current_data()
    projects = []
    for project in data["projects"]:
        folder, rest = project["path"].split("/", 1)
        projects.append({"path": f"{former[folder]}/{rest}", "name": project["name"], "category": project["category"],
                         "status": project["status"], "summary": project["summary"], "components": project["components"]})
    return {"board": data["board"], "projects": projects}


# The list code of the page until 2026-12-31, reduced to what decided which projects were shown.
OLD_FILTER = """(function (data, folders) {
  let shown = 0;
  for (const folder of folders) shown += data.projects.filter((project) => project.path.startsWith(folder + "/")).length;
  return shown;
})(args[0], args[1])"""
COUNT_SHOWN = "catalog.groups(catalog.normalise(args[0]), '').reduce((sum, group) => sum + group.projects.length, 0)"


def test_fixture_old_page_on_new_data_shows_nothing():
    """The fault of 2026-12-29, kept as a fixture: directory names in the page, renamed directories in the data."""
    former_folders = [category["former_folders"][0] for category in CATALOG]
    data = current_data()
    assert run_js(OLD_FILTER, data, former_folders)["value"] == 0
    assert run_js(OLD_FILTER, data_before_the_rename(), former_folders)["value"] == len(data["projects"])


def test_new_page_lists_every_project_of_the_current_data():
    data = current_data()
    assert data["schema"] == 2 and [category["id"] for category in data["categories"]] == [category["id"] for category in CATALOG]
    assert run_js(COUNT_SHOWN, data)["value"] == len(data["projects"])
    headings = run_js("catalog.groups(catalog.normalise(args[0]), '').map((group) => group.title)", data)["value"]
    assert headings == [category["title"] for category in CATALOG if any(p["category"] == category["id"] for p in data["projects"])]


def test_inverse_new_page_on_old_data_lists_every_project():
    """A page of today that receives the data of the previous layout still shows all of it."""
    old = data_before_the_rename()
    assert run_js(COUNT_SHOWN, old)["value"] == len(old["projects"])
    stripped = {"board": old["board"], "projects": [{k: v for k, v in project.items() if k != "category"} for project in old["projects"]]}
    assert run_js(COUNT_SHOWN, stripped)["value"] == len(old["projects"]), "without a category a project is still listed, under its folder"


def test_a_directory_can_be_renamed_again_without_touching_the_page():
    data = current_data()
    for project in data["projects"]:
        folder, rest = project["path"].split("/", 1)
        project["path"] = f"renamed_{folder}/{rest}"
    for category in data["categories"]:
        category["former_folders"].append(category["folder"])
        category["folder"] = "renamed_" + category["folder"]
    assert run_js(COUNT_SHOWN, data)["value"] == len(data["projects"])
    before = current_data()["projects"][0]["path"]
    found = run_js("(catalog.resolve(catalog.normalise(args[0]), args[1]) || {}).canonical", data, before)["value"]
    assert found == "renamed_" + before, "an address with the directory name of before opens the project at its new path"


def test_unknown_category_is_listed_under_its_own_heading():
    data = current_data()
    data["projects"].append({"id": "kit/space_probe", "path": "kits_for_schools/space_probe", "name": "Space Probe", "category": "kit", "summary": ""})
    groups = run_js("catalog.groups(catalog.normalise(args[0]), '').map((g) => [g.title, g.projects.length, g.unknown])", data)["value"]
    assert groups[-1] == ["Other projects: Kit", 1, True]
    assert sum(count for _, count, _ in groups) == len(data["projects"])


def test_the_four_reasons_for_a_short_list_are_told_apart():
    data = current_data()
    state = "catalog.listState(catalog.normalise(args[0]), args[1])"
    assert run_js(state, data, "")["value"] == "ok"
    assert run_js(state, data, "zzzz-no-such-part")["value"] == "no-match"
    assert run_js(state, {**data, "projects": []}, "")["value"] == "empty"
    assert run_js("catalog.normalise(args[0])", {**data, "schema": 99})["error"] == "incompatible"
    assert run_js("catalog.normalise(args[0])", {"board": {}})["error"] == "incompatible"
    assert run_js("catalog.normalise(args[0])", None)["error"] == "incompatible"


def test_addresses_stable_id_former_directory_and_folder_alone():
    data = current_data()
    project = next(p for p in data["projects"] if p["id"] == "application/smart_home_touch_control")
    former = next(c for c in CATALOG if c["id"] == "application")["former_folders"][0]
    resolve = "(catalog.resolve(catalog.normalise(args[0]), args[1]) || { canonical: null }).canonical"
    for address in (project["path"], project["id"], f"{former}/smart_home_touch_control", "#" + project["path"], "smart_home_touch_control"):
        assert run_js(resolve, data, address)["value"] == project["path"], address
    assert run_js(resolve, data, "application/no_such_project")["value"] is None


def test_every_project_has_a_stable_id_that_names_no_directory():
    data = current_data()
    folders = {category["folder"] for category in CATALOG}
    ids = [project["id"] for project in data["projects"]]
    assert len(set(ids)) == len(ids)
    for project in data["projects"]:
        category, slug = project["id"].split("/", 1)
        assert category == project["category"] and category in {c["id"] for c in CATALOG}
        assert project["path"].endswith("/" + slug) and not any(folder in project["id"] for folder in folders)


def test_the_page_keeps_no_directory_name_and_no_fallback_to_the_main_branch():
    script = (STUDIO / "studio.js").read_text(encoding="utf-8")
    for category in CATALOG:
        assert category["folder"] not in script, "studio.js must take the catalogs from the data, not from its own code"
    assert "raw.githubusercontent.com" not in script, "a picture from the main branch would be of another revision than the list"
    assert "nanokitCatalog" in script and "nanokitRelease" in script and "history.replaceState" in script
    order = (STUDIO / "index.html").read_text(encoding="utf-8")
    assert order.index('src="release.js"') < order.index('src="catalog.js"') < order.index('src="studio.js"')


def test_the_tools_agree_on_the_four_catalogs():
    """generate.py and source_index.py read registry/catalog.yaml; the two tools with a list of their own must match it."""
    folders = [category["folder"] for category in CATALOG]
    import firmware_bundle
    import update_repository_index
    assert list(firmware_bundle.AREAS) == folders
    assert set(update_repository_index.PROJECT_AREAS) == set(folders)
    assert all((ROOT / folder).is_dir() for folder in folders)
    assert all(not (ROOT / former).exists() for category in CATALOG for former in category["former_folders"])


# ------------------------------------------------------------------------------------------- one release


def assembled(tmp_path: Path) -> Path:
    site = tmp_path / "site"
    studio = site / "circuit-studio"
    (studio / "views" / "area" / "demo").mkdir(parents=True)
    (studio / "views" / "area" / "demo" / "circuit-view.svg").write_text("<svg/>", encoding="utf-8")
    (studio / "views" / "area" / "demo" / "design.json").write_text('{"format": "nanokit-design"}', encoding="utf-8")
    (studio / "code").mkdir()
    (studio / "code" / "index.json").write_text(json.dumps({"commit": "a" * 40, "projects": {}}), encoding="utf-8")
    (studio / "index.html").write_text(
        '<meta name="viewport" content="x">\n<link rel="stylesheet" href="studio.css">\n<a href="../">Docs</a>\n'
        '<script src="release.js" defer></script>\n<script src="studio.js" defer></script>\n'
        '<script type="module" src="board-tools.js"></script>\n<script src="https://example.org/x.js"></script>\n', encoding="utf-8")
    for name in ("studio.css", "release.js", "studio.js", "board-tools.js", "code-debug.js", "parts.js"):
        (studio / name).write_text(f"/* {name} */", encoding="utf-8")
    (studio / "studio-data.json").write_text(json.dumps({"schema": 2, "projects": [{"path": "area/demo"}]}), encoding="utf-8")
    (site / "firmware").mkdir()
    (site / "firmware" / "index.json").write_text(json.dumps({"commit": "a" * 40, "targets": []}), encoding="utf-8")
    return site


def test_build_puts_every_file_of_the_deployment_into_one_release(tmp_path):
    site = assembled(tmp_path)
    site_release.build(site, "a" * 40)
    studio = site / "circuit-studio"
    name = "a" * 12
    info = json.loads((studio / "release.json").read_text(encoding="utf-8"))
    assert info["release"] == name and info["commit"] == "a" * 40 and info["schema"]["catalog"] == 2
    page = (studio / "index.html").read_text(encoding="utf-8")
    assert f'src="r/{name}/studio.js"' in page and f'href="r/{name}/studio.css"' in page and f'src="r/{name}/board-tools.js"' in page
    assert 'href="../"' in page and 'src="https://example.org/x.js"' in page, "links out of the studio are left alone"
    assert f'name="nanokit-release" content="{name}"' in page
    assert json.loads((studio / "r" / name / "studio-data.json").read_text(encoding="utf-8"))["release"] == name
    assert (studio / "r" / name / "views" / "area" / "demo" / "circuit-view.svg").is_file()
    assert not (studio / "r" / name / "index.html").exists(), "one entry point"
    assert site_release.check(site) == []


def test_addresses_of_the_previous_layout_move_a_cached_page_forward(tmp_path):
    site = assembled(tmp_path)
    site_release.build(site, "b" * 40)
    studio = site / "circuit-studio"
    for script in site_release.LEGACY_SCRIPTS:
        text = (studio / script).read_text(encoding="utf-8")
        assert "location.reload()" in text and "sessionStorage" in text and 'cache: "reload"' in text, script
    assert not (studio / "parts.js").exists() and not (studio / "release.js").exists(), "new scripts exist in the release only"
    assert "release" not in json.loads((studio / "studio-data.json").read_text(encoding="utf-8")), "the data the previous page reads is left as it was"
    site_release.build(assembled(tmp_path / "second"), "c" * 40, legacy=False)
    assert not (tmp_path / "second" / "site" / "circuit-studio" / "studio.js").exists()


def test_check_reports_a_site_that_mixes_revisions(tmp_path):
    site = assembled(tmp_path)
    site_release.build(site, "a" * 40)
    studio = site / "circuit-studio"
    name = "a" * 12
    assert site_release.check(site) == []
    (site / "firmware" / "index.json").write_text(json.dumps({"commit": "f" * 40, "targets": []}), encoding="utf-8")
    assert any("firmware list" in problem for problem in site_release.check(site))
    (site / "firmware" / "index.json").write_text(json.dumps({"commit": "a" * 40, "targets": []}), encoding="utf-8")
    (studio / "r" / name / "views" / "area" / "demo" / "circuit-view.svg").unlink()
    assert any("no circuit view" in problem for problem in site_release.check(site))
    data = studio / "r" / name / "studio-data.json"
    data.write_text(json.dumps({"schema": 2, "release": "other", "projects": []}), encoding="utf-8")
    assert any("does not carry the release" in problem for problem in site_release.check(site))
    (studio / "r" / "stale").mkdir()
    assert any("other releases" in problem for problem in site_release.check(site))


def test_release_name_is_safe_as_a_directory():
    assert site_release.release_name("0123456789abcdef0123456789abcdef01234567") == "0123456789ab"
    assert site_release.release_name(" test a/b ") == "test-a-b"
    with pytest.raises(SystemExit):
        site_release.release_name("///")


def test_the_deploy_workflow_builds_and_checks_the_release():
    workflow = (ROOT / ".github" / "workflows" / "deploy-documentation.yml").read_text(encoding="utf-8")
    assert 'tools/site_release.py build --site _site --release "$GITHUB_SHA"' in workflow
    assert "tools/site_release.py check --site _site" in workflow
    assert workflow.index("tools/source_index.py --out") < workflow.index("tools/site_release.py build") < workflow.index("upload-pages-artifact")
