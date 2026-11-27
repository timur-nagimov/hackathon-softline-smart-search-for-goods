"""Experiment: freeze collection-time objects and raise the young-generation threshold."""

import gc
import os


def pytest_collection_finish(session):
    mode = os.environ.get("GC_MODE", "")
    if "freeze" in mode:
        gc.collect()
        gc.freeze()
    if "threshold" in mode:
        gc.set_threshold(20000, 20, 20)
