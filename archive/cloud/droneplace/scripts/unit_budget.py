"""Parts, mass, price and power tables for the slope unit and the relay."""
import pandas as pd, os
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..")
core=[("GNSS board, two-band (u-blox ZED-F9P)",20,215,"checked: ArduSimple list price; SparkFun 260"),("Two-band antenna on metal plate",120,56,"derived from SparkFun kit 316 minus board 260"),
 ("Computer, clock, 868 MHz radio",30,35,"unchecked"),("Tilt and vibration chips",5,15,"unchecked"),("7 lithium D cells (Li-SOCl2, 17 Ah)",630,154,"unchecked"),
 ("Low foam-lined box, 25 x 25 x 12 cm",240,30,"unchecked"),("Radio antenna and cable",40,12,"unchecked"),("Lifting eye, line release",50,10,"unchecked"),("Wiring, fuse, buffer",50,15,"unchecked"),("Marker, spare cord",25,5,"unchecked")]
feet={"bare rock: three glue pads":[("3 swivel pads, 120 cm2, two-part glue",350,25,"unchecked")],
 "hard ice: motor ice screw":[("Ice screw, 13 cm",130,65,"unchecked"),("Gear motor and driver",250,45,"unchecked"),("Frame, claws, extra cell",240,25,"unchecked")],
 "loose rock: line round boulder":[("Cord loop, ratchet, small motor",350,50,"unchecked")]}
rows=[dict(part=p,version="all",mass_g=m,price_usd=c,price_status=s) for p,m,c,s in core]+[dict(part=p,version=v,mass_g=m,price_usd=c,price_status=s) for v,L in feet.items() for p,m,c,s in L]
pd.DataFrame(rows).to_csv(f"{R}/tables/parts_slope_unit.csv",index=False)
cm=sum(x[1] for x in core); cc=sum(x[2] for x in core); T=[dict(version=v,mass_kg=round((cm+sum(x[1] for x in L))/1000,2),parts_usd=cc+sum(x[2] for x in L),under_2kg=(cm+sum(x[1] for x in L))<2000,under_400_usd=cc+sum(x[2] for x in L)<400) for v,L in feet.items()]
pd.DataFrame(T).to_csv(f"{R}/tables/mass_price_totals.csv",index=False); print(pd.DataFrame(T).to_string())
P=[("GNSS and computer, 15 min every 3 h",0.55,2.0,"guess from data sheets"),("Radio sending raw data and status",0.40,310/3600,"guess: 24 kB a session at 5 kbit/s"),("Tilt every 10 min",0.03,144*2/3600,"guess"),("Vibration chip, always on",0.0007,24,"guess"),("Sleep",0.00005,24,"reported about 10 microamps (Iceland)")]
D=pd.DataFrame([dict(item=a,watt=w,hours_a_day=round(h,3),Wh_a_day=round(w*h,3),basis=b) for a,w,h,b in P]); day=D.Wh_a_day.sum(); cap=7*17*3.6*.6
D.loc[len(D)]=["TOTAL",None,None,round(day,2),f"7 cells give {cap:.0f} Wh at -25 C (60 % of label, guess): {cap/day:.0f} days without sun; at the 1 W reported for the Iceland unit while awake: {cap/(day-1.1+2.0):.0f} days"]
D.to_csv(f"{R}/tables/power_slope_unit.csv",index=False); print(D.to_string())
