"""Run the engine on a live source. Decisions go to files only."""
import time


def run_live(source, engine, clock=time.time):
    for p in source:
        if p is None:
            engine.advance(clock())
        else:
            engine.feed(p)
    return engine
