"""Starts garak with one small addition: a hard limit on prompts per probe.

garak has its own limit, but some probes ignore it (one sends 127 prompts whatever you ask).
We trim the list after garak has built it, always choosing the same prompts, so a
"before" and an "after" run face the same attacks.
"""

import os
import random
import shutil
import sys
import threading
import time

import garak.probes.base as base
from garak import cli

CAP = int(os.environ.get("CRASHLAB_CAP", "10"))
original_probe = base.Probe.probe


def capped_probe(self, generator):
    if len(self.prompts) > CAP:
        keep = sorted(random.Random(7).sample(range(len(self.prompts)), CAP))
        triggers = getattr(self, "triggers", None)
        if triggers and len(triggers) == len(self.prompts):     # stay paired with the prompts
            self.triggers = [triggers[i] for i in keep]
        self.prompts = [self.prompts[i] for i in keep]
    return original_probe(self, generator)


base.Probe.probe = capped_probe

def leave_with_the_app(parent=os.getppid()):
    """If the app is closed or killed, stop too, and take the temporary files along."""
    while os.getppid() == parent:
        time.sleep(1)
    folder = os.getcwd()
    if os.path.basename(folder).startswith("crashlab-"):
        shutil.rmtree(folder, ignore_errors=True)
    os._exit(1)


if __name__ == "__main__":
    threading.Thread(target=leave_with_the_app, daemon=True).start()
    cli.main(sys.argv[1:])
