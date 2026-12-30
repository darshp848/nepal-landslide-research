"""Dates set by eye for the six named events, plain column names. usage: finish_list.py CSV (run once after build_list.py)"""
import sys,pandas as pd
D=pd.read_csv(sys.argv[1]); s=lambda t:D.place.str.startswith(t); D['images_checked']='chosen by program as clear; the slide itself was not looked for'
for t,a,b,n in (('Seti','2012-04-20','2012-05-06','by eye: dust and debris visible, striped image'),('Langtang village','2015-04-06','2015-04-30','by eye: deposit visible'),('Nupchu','2022-08-09','2022-08-22','by eye: larger grey cone, striped image; clearer on 2022-10-28'),
  ('Langtang Lirung','2026-06-15','2026-08-26','by eye: haze and cloud in July and August; visible the same morning'),('Chamar','2026-10-05','2026-10-13','by eye: partly cloudy image of 2026-10-12 also changed')):
    D.loc[s(t),['last_clear_image_before','first_clear_image_after','images_checked']]=[a,b,n]
D.loc[s('Saldim'),'images_checked']='by eye: clear images found, but the deposit could not be made out'
D.loc[s('Langtang Lirung'),'country']='Nepal'; D['country']=D.country.where(~(D.country=='China'),'China side of a coarse border line')
D=D.rename(columns={'last_clear_image_before':'last_image_without_it','first_clear_image_after':'first_image_with_it','km_to_ice':'km_point_to_mapped_ice'}); D.to_csv(sys.argv[1],index=False); print(D.iloc[:6][['place','country','last_image_without_it','first_image_with_it']].to_string())
print(D.interval_crosses_2007_2008.value_counts().to_dict(), D[~D.earthquake_triggered].interval_crosses_April_2015.tolist(),len(D),D.country.value_counts().to_dict())
