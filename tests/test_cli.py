import json
import os

import pytest

from fakes import fake_env, write
from win_disk_doctor import __version__
from win_disk_doctor.cli import main
from win_disk_doctor.locations import LOCATIONS
from win_disk_doctor.report import format_size, render_text
from win_disk_doctor.scanner import Result


def result(index, status, size=0):
    return Result(LOCATIONS[index], status, size, 1 if size else 0, 0)


@pytest.mark.parametrize(
    "size, text",
    [
        (0, "0 B"),
        (1023, "1023 B"),
        (1024, "1.0 KB"),
        (1536 * 1024, "1.5 MB"),
        (3 * 1024 ** 3, "3.0 GB"),
    ],
)
def test_format_size(size, text):
    assert format_size(size) == text


def test_largest_first_and_partial_is_a_minimum():
    text = render_text([result(0, "ok", 10), result(1, "partial", 2048)])
    assert text.index("Windows temporary files") < text.index("Your temporary files")
    assert "at least 2.0 KB" in text


@pytest.mark.parametrize(
    "status, words",
    [
        ("denied", "no access"),
        ("missing", "not found"),
        ("unavailable", "location unknown"),
        ("link", "is a link"),
    ],
)
def test_unmeasured_locations_show_no_size(status, words):
    block = details([result(0, status)])
    assert words in block
    assert "0 B" not in block


def summary(results):
    return render_text(results).split("Details")[0]


def details(results):
    return render_text(results).split("Details")[1].split("Sizes are")[0]


def test_summary_comes_first_with_one_total_per_label():
    # index 0 and 1 are "check first", 4 is "safe", 7 is "leave alone"
    text = summary([result(0, "ok", 1024), result(1, "ok", 1024), result(4, "ok", 100), result(7, "ok", 5)])
    assert "safe         100 B" in text
    assert "check first  2.0 KB" in text
    assert "leave alone  5 B" in text


@pytest.mark.parametrize("status", ["partial", "denied", "unavailable", "link", "not_folder"])
def test_summary_total_is_a_minimum_when_an_item_is_not_fully_measured(status):
    text = summary([result(4, "ok", 100), result(5, status)])
    assert "safe         at least 100 B" in text


def test_summary_does_not_show_zero_when_nothing_could_be_measured():
    assert "safe         not measured" in summary([result(4, "denied")])


def test_summary_shows_zero_when_there_is_nothing_there():
    assert "safe         0 B" in summary([result(4, "missing")])


def test_output_never_contains_real_paths(tmp_path, capsys):
    env = fake_env(tmp_path)
    write(os.path.join(env["TEMP"], "secret-name.bin"), 10)
    for arguments in ([], ["--json"]):
        assert main(arguments, env=env) == 0
        output = capsys.readouterr().out
        assert "%TEMP%" in output
        assert tmp_path.name not in output
        assert "secret-name" not in output
        output.encode("ascii")


def test_json_fields(tmp_path, capsys):
    env = fake_env(tmp_path)
    write(os.path.join(env["TEMP"], "a.bin"), 10)
    main(["--json"], env=env)
    first = json.loads(capsys.readouterr().out)["locations"][0]
    assert first["id"] == "user-temp"
    assert (first["status"], first["size_bytes"], first["label"]) == ("ok", 10, "check first")


def test_json_size_is_null_when_not_measured(capsys):
    main(["--json"], env={})
    items = json.loads(capsys.readouterr().out)["locations"]
    assert {item["size_bytes"] for item in items} == {None}


def test_version(capsys):
    with pytest.raises(SystemExit) as stop:
        main(["--version"], env={})
    assert stop.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_not_a_folder_is_explained_without_an_admin_hint():
    block = details([result(0, "not_folder")])
    assert "not a folder, not measured" in block
    assert "administrator" not in block


@pytest.mark.parametrize("status", ["partial", "denied"])
def test_summary_suggests_an_administrator_terminal_once_when_reading_failed(status):
    text = summary([result(4, status, 10 if status == "partial" else 0), result(5, status)])
    assert text.count("administrator terminal") == 1


@pytest.mark.parametrize("status", ["ok", "missing", "unavailable", "link", "not_folder"])
def test_summary_has_no_administrator_hint_when_it_would_not_help(status):
    assert "administrator" not in summary([result(4, status)])


@pytest.mark.parametrize(
    "variable, location_id", [("PIP_CACHE_DIR", "pip-cache"), ("npm_config_cache", "npm-cache")]
)
def test_moved_cache_is_measured_and_needs_checking(tmp_path, capsys, variable, location_id):
    env = fake_env(tmp_path)
    env[variable] = os.path.join(str(tmp_path), "moved")
    write(os.path.join(env[variable], "package.bin"), 10)
    main(["--json"], env=env)
    output = capsys.readouterr().out
    item = next(i for i in json.loads(output)["locations"] if i["id"] == location_id)
    assert (item["status"], item["size_bytes"], item["label"]) == ("ok", 10, "check first")
    assert item["path"] == "%{}%".format(variable)
    assert tmp_path.name not in output


def test_empty_cache_variable_keeps_the_default(capsys, tmp_path):
    env = fake_env(tmp_path)
    env["PIP_CACHE_DIR"] = ""
    main(["--json"], env=env)
    item = next(i for i in json.loads(capsys.readouterr().out)["locations"] if i["id"] == "pip-cache")
    assert (item["path"], item["label"]) == (r"%LOCALAPPDATA%\pip\Cache", "safe")
