import json
import os
import subprocess
from pathlib import Path

import pytest

from sfca_bible import app, plan

TESTS = Path(__file__).parent / "app"


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("site") / "app"
    app.build(out)
    return out


def node(built: Path, *args: str) -> str:
    env = {**os.environ, "APP": str(built)}
    done = subprocess.run(
        ["node", *args], check=False, env=env, capture_output=True, text=True
    )
    assert done.returncode == 0, done.stdout + done.stderr
    return done.stdout


def test_app(built):
    node(built, "--test", str(TESTS / "plan.test.js"))


def test_same_days_as_the_calendar(built):
    """The app works out the days by itself: they must be those of `plan.reading`."""
    script = """
      const { readings, addDays } = await import(`file://${process.env.APP}/plan.js`);
      const days = {};
      for (let day = "2020-01-01"; day < "2051"; day = addDays(day, 1)) days[day] = readings(day);
      console.log(JSON.stringify(days));
    """
    ours = {
        str(day): [str(passage) for passage in passages]
        for year in range(2020, 2051)
        for day, passages in plan.reading(year)
    }
    assert json.loads(node(built, "--input-type=module", "-e", script)) == ours


def test_kept_for_offline_use(built):
    worker = (built / "sw.js").read_text(encoding="utf-8")
    assert "__" not in worker
    for name in ("./", "index.html", "app.js", "data.js", "text.js", "style.css"):
        assert f'"{name}"' in worker
    assert '.woff2",' not in worker
