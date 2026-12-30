"""Compare the polygons used in the two published NISAR papers with our scar outline, and project Meena's vector to line of sight.
Meena crown box: 85.5245-85.5400 E, 28.2847-28.2970 N (p.3). UNOSAT D centroid from Kutoglu p.4."""
import sys, math, json, glob
import geopandas as gpd
from shapely.geometry import box, Point
R = "./"
crown = gpd.GeoSeries([box(85.5245, 28.2847, 85.5400, 28.2970)], crs=4326).to_crs(32645).iloc[0]
D = gpd.GeoSeries([Point(85.52132, 28.28913)], crs=4326).to_crs(32645).iloc[0]
star = gpd.GeoSeries([Point(85.52985, 28.29041)], crs=4326).to_crs(32645).iloc[0]
print("crown box km2", round(crown.area / 1e6, 3))
rgi = gpd.read_file(R + "data/nisar/rgi7_clip.geojson").to_crs(32645).union_all()
print("crown inside RGI7 share", round(crown.intersection(rgi).area / crown.area, 2), "| star in RGI7:", rgi.contains(star))
for f in sys.argv[1:]:
    s = gpd.read_file(R + f).to_crs(32645)
    if "zone" in s: s = s[s.zone == "scar"]
    s = s.union_all()
    i = s.intersection(crown).area
    print(f, "km2", round(s.area / 1e6, 3), "| share of our scar in Meena crown", round(i / s.area, 2), "| share of crown that is our scar", round(i / crown.area, 2),
          "| scar inside RGI7", round(s.intersection(rgi).area / s.area, 2), "| star inside:", s.contains(star), "dist m", round(s.distance(star)),
          "| D centroid inside:", s.contains(D), "dist m", round(s.distance(D)))
# horizontal vector -> slant range, vertical set to zero as Meena does; ground-range azimuth 255.5 deg, incidence 39.1 deg
g, inc = 255.5, math.radians(39.1)
print("Meena mean vector 1.72 m @278 -> slant range", round(1.72 * math.cos(math.radians(278 - g)) * math.sin(inc), 2), "m away from radar")
for m in (0.96, 0.99, 0.54, 0.30): print("median magnitude", m, "m -> at most", round(m * math.sin(inc), 2), "m slant range if all along range")
print("Kutoglu D: 36.55 mm raw, 0.37 mm vs ring; cycles for 57 cm at 12.06 cm per fringe:", round(57 / 12.06, 1))
