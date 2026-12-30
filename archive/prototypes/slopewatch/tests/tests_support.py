from datetime import datetime, timedelta, timezone

from slopewatch.watch import FileRecord


def rec(track="098", when="2026-09-24T23:39", urgent=False, product="GOFF", delay_h=45.0, level=2, frame="016"):
    t = datetime.fromisoformat(when).replace(tzinfo=timezone.utc)
    return FileRecord(name=f"{product}{track}{when}{urgent}{frame}", satellite="nisar", level=level, urgent=urgent, product=product, track=track, direction="A",
                      frame=frame, image_start=t, image_end=t, older_image=None, published=t + timedelta(hours=delay_h), url="")
