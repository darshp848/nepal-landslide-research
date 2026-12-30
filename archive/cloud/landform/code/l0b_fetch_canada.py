"""Added after the freeze, for reruns only: the 3 arc-second SRTM 2.1 tiles that l1_prep reads for the Canadian side of Glacier Bay.
The first run fetched them by a shell command. The mirror lists these files without the dot before "hgt".
Also puts the saved earthquake lists where l2_freeze looks for them. Optional argument: another data folder."""
import subprocess, sys, pathlib, shutil
D=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else './work/data'); (D/'srtm3').mkdir(parents=True,exist_ok=True)
for t in ['N58W137','N58W138','N58W139','N59W136','N59W137','N59W138','N59W139']:
    subprocess.run(['curl','-sSf','-o',str(D/'srtm3'/(t+'.hgt.zip')),f'https://srtm.kurviger.de/SRTM3/North_America/{t}hgt.zip'],check=True)
I=pathlib.Path(__file__).resolve().parent.parent/'inputs'
for q in ('eq_ak.csv','eq_hma.csv'):
    if not (D/q).exists(): shutil.copy(I/q,D/q)
