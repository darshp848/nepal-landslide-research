"""CC BY. Approximate redrawing, not original GIS. See sources.md."""
import geopandas as gpd,numpy as np,xml.etree.ElementTree as ET
from shapely.geometry import Polygon,Point
# PDF physical page 9, panel 5a. Pixel coordinates relative to crop from
# pdftoppm -f 9 -l 9 -scale-to 2480 -x 290 -y 1070 -W 1230 -H 706 -singlefile -png web/eps.pdf trace
boundaries="""258 640 274 635 280 647 280 657 265 658
70 424 88 414 99 418 100 431 86 446 74 445
264 67 301 62 311 70 296 95 297 121 266 158 264 177 251 174 247 137 269 121
363 78 392 87 401 96 430 103 441 164 426 181 403 162 373 155 371 103 362 96
581 219 596 192 615 171 625 173 655 207 646 218 615 210 613 226 597 238
641 144 650 139 664 159 660 177 651 177
633 253 648 236 662 234 662 253 649 267 634 268
613 328 630 325 632 349 619 348
922 138 928 117 955 93 961 68 977 66 1003 97 979 134 968 134 967 114 949 129 961 143 935 161 927 156
992 157 1004 122 1014 125 1014 143 1002 160
1020 165 1039 136 1048 138 1058 181 1044 191 1029 187
1069 192 1075 179 1089 178 1084 200 1072 204
956 199 965 187 976 188 978 205 999 204 1003 221 994 236 965 243
1012 254 1033 239 1045 244 1051 264 1013 267
875 322 885 301 903 300 903 323 879 333
939 264 950 266 967 288 968 311 976 318 975 332 955 328 951 300 938 289
968 395 979 381 992 383 990 410 980 409
943 425 958 405 969 418 962 448 953 449
1055 438 1065 428 1083 432 1083 443 1063 455 1054 451
1087 558 1099 540 1136 543 1136 566 1121 583 1088 570"""
areas=[.14,.24,1.22,1.72,.90,.20,.26,.16,1.29,.22,.52,.14,.65,.31,.26,.49,.19,.26,.20,.61]
def optical():
 polys=[]
 for line in boundaries.splitlines():
  x,y=np.fromstring(line,sep=' ').reshape(-1,2).T
  polys.append(Polygon(np.c_[85.75+(x-119)*.2/1039,27.95-(y-71)*.1/587]))
 return gpd.GeoDataFrame(dict(source_id=range(1,21),km2=areas,cm_yr=[np.nan]*3+[np.hypot(11,146)]+[np.nan]*16),geometry=polys,crs=4326).to_crs(32645)
def radar():
 pts=[];vel=[];area=[]
 for row in list(ET.parse('web/lac.xml').iter('tr'))[1:]:
  x=[''.join(t.itertext()) for t in row]
  pts.append(Point(*map(float,x[1].replace('°','').split(','))))
  vel.append(float(x[5].split('±')[0])*100);area.append(float(x[3].replace(',',''))/1e6)
 assert len(pts)==11
 a=gpd.GeoDataFrame(dict(source_id=range(1,12),km2=area,cm_yr=vel),geometry=pts,crs=4326).to_crs(32645)
 a.geometry=a.buffer(np.sqrt(a.km2*1e6/np.pi))
 return a
if __name__=='__main__':
 for a in [optical(),radar()]:print(len(a),a.area.sum()/1e6,a.km2.sum(),a.is_valid.sum())
