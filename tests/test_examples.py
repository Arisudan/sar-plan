from pathlib import Path

import pytest

from sweepsar.cli import load_polygon, main

EXAMPLES = sorted((Path(__file__).parent.parent / "examples").glob("*.*"))


def test_examples_exist():
    assert len(EXAMPLES) >= 3


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_every_example_plans(path, capsys):
    assert len(load_polygon(str(path))) >= 4
    assert main(["plan", str(path), "--altitude", "60", "--speed", "10"]) == 0
    assert "flight lines:" in capsys.readouterr().out
