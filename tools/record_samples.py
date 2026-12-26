"""Records the sample tests shipped with the app. Usage: python tools/record_samples.py qwen2.5:1.5b qwen2.5:7b"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from crashlab.catalog import TESTS
from crashlab.providers import Target
from crashlab.runner import Run
from crashlab.seatbelts import BELTS
from crashlab.store import Store

out = Path(__file__).resolve().parent.parent / "samples"
for model in sys.argv[1:]:
    for name, belts in (("bare", ()), ("belts", tuple(BELTS))):
        store = Store()
        run = Run(Target("ollama", model), [t.id for t in TESTS], 10, belts, store=store)
        run.thread.join()
        print(model, name, run.state, run.error, f"{run.finished - run.started:.0f}s", flush=True)
        if run.state == "done":
            (out / f"{model.replace(':', '-').replace('.', '_')}-{name}.json").write_text(store.export(run.id), encoding="utf-8")
