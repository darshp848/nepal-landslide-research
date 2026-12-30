"""Live data sources. Each one is a plug-in: anything that yields engine.Packet in order of arrival will do.

A source yields None when nothing has arrived for a while, so that the engine's clock keeps running.
Both sources here only read open data. Nothing in this package sends anything.
"""
