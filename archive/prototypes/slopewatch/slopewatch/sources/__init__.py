"""One module per satellite. Each offers list_files(box, since) -> (list of FileRecord, list of names it could not read)."""


def get_source(name):
    if name == "nisar":
        from . import nisar
        return nisar
    if name == "sentinel1":
        raise NotImplementedError("Sentinel-1 is not built. Add sources/sentinel1.py with list_files(box, since).")
    raise KeyError(f"unknown satellite '{name}'")
