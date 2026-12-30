"""Blind sheets for the boxes around the four known Nepal events. usage: nepal4.py CACHE"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import blind
W=sys.argv[1]; H=os.path.dirname(os.path.abspath(__file__))
for i,b in enumerate(('n4_lang','n4_seti','n4_cham')): blind.build(f'{W}/{b}',H+'/model.joblib',f'{W}/{b}_blind',1990,2026,8,6,20261224+i,W=W)
