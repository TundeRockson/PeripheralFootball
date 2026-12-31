# Posts

Each post gets its own folder, named by month and topic, such as `2027-01-hot-streaks`.

```
2027-01-hot-streaks/
  README.md      question, answer, data, how to run it, link to the post
  analysis.py    or analysis.sql; runs from top to bottom
  data/          small summary files behind the charts, never raw data
  charts/        final images
```

The post's README also answers the checks a finding has to survive before it's written up: sample size, whether it holds
in each season, who is missing from the data, penalties, game state, regression, a simple baseline, missing data that
looks like zero, and whether someone has already written it.

To use the shared code, start `analysis.py` with:

```python
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from shared import sources, style
```
