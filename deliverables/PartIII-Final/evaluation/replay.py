# Run with the app environment, passing the main app directory as argument.
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from backend.rules import LEASE_RULES, regression_metrics
samples=json.loads(Path(__file__).with_name('regression-v0.2.json').read_text(encoding='utf8'))
metrics,detail=regression_metrics(LEASE_RULES,samples)
print(len(samples), metrics, len(detail['failures']))
