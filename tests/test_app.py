import json
import subprocess
from pathlib import Path

from sfca_bible import plan

ROOT = Path(__file__).parents[1]
COMMAND = ROOT / "node_modules" / ".bin" / "bible-reading-plans"


def test_same_days_as_the_calendar(tmp_path):
    """The app works out the days by itself: they must be those of `plan.reading`."""
    out = tmp_path / "app"
    subprocess.run([COMMAND, "build", ROOT / "app", "--out", out], check=True)
    script = """
      const { readings, addDays } = await import(`file://${process.argv[1]}/plan.js`);
      const days = {};
      for (let day = "2020-01-01"; day < "2051"; day = addDays(day, 1)) days[day] = readings(day);
      console.log(JSON.stringify(days));
    """
    command = ["node", "--input-type=module", "-e", script, str(out)]
    done = subprocess.run(command, check=True, capture_output=True, text=True)
    assert json.loads(done.stdout) == {
        str(day): [str(passage) for passage in passages]
        for year in range(2020, 2051)
        for day, passages in plan.reading(year)
    }
