import subprocess,hashlib,pathlib
for lat in [27,28]:
 for lon in [84,85,86]:
  t=f'Copernicus_DSM_COG_10_N{lat}_00_E0{lon}_00_DEM'
  u=f'https://copernicus-dem-30m.s3.amazonaws.com/{t}/{t}.tif'
  p=pathlib.Path('raw/'+t+'.tif')
  if not p.exists():
   status=subprocess.check_output(['curl','-sS','--max-time','120','-w','%{http_code}','-o',str(p),u]).decode()
   print(u,status,p.stat().st_size,flush=True)
   if status not in ['200','404']:break
 else:continue
 break
u='https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N27E084_Map.tif'
subprocess.run(['curl','-sS','--max-time','180','-w','%{http_code}','-o','raw/cover.tif',u])
