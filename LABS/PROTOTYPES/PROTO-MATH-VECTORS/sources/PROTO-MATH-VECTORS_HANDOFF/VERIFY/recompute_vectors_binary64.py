import math
FEE=10.64; FEE_C=11.85
def rate5(x): return round(x,5)
def trunc5(x): return math.trunc(x*100000)/100000
def expected(qty,rate,fee=FEE):
    if rate<=0: return 0.0
    base=qty*rate
    return round(math.floor((base+fee)*100)/100,2)
def owed(exp,paid): return round(exp-paid,2)
rows=[]
def rec(vid,label,**kw): rows.append((vid,label,kw))
# V-01
e=expected(30,rate5(4.15230)); rec("V-01","AAC brand",rate=4.1523,expected=e,owed=owed(e,118.00))
# V-02
e=expected(90,rate5(0.28450)); rec("V-02","AAC generic FUL higher",rate=0.2845,expected=e,base=90*0.2845)
# V-03
e=expected(90,0.192); rec("V-03","FUL wins",expected=e,owed=owed(e,25.00))
# V-04
e=expected(60,0.25); rec("V-04","tie FUL==AAC",expected=e)
# V-05
r=rate5(trunc5(148.50/100/1)); e=expected(30,r); rec("V-05","GWAC",rate=r,expected=e,owed=owed(e,50.00))
# V-06
pu=trunc5(892.34/30/1); r=rate5(pu*0.96); e=expected(30,r); rec("V-06","BWAC",perunit=pu,rate=r,base=30*r,expected=e,owed=owed(e,800.00))
pu_r=round(892.34/30/1,5); r2=rate5(pu_r*0.96); rec("V-06alt","BWAC if rounded not truncated",perunit=pu_r,rate=r2,expected=expected(30,r2))
# V-07
e=expected(100,0.185); rec("V-07","FUL vs GWAC",expected=e,owed=owed(e,26.00))
# V-08
e=expected(100,0.249); rec("V-08","tie FUL==GWAC",expected=e)
# V-09
pu=trunc5(450/60/1); r=rate5(pu*0.96); e=expected(60,r); rec("V-09","brand FUL excluded",rate=r,expected=e,if_ful=expected(60,5.0))
# V-10
pu=trunc5(60/100/1); rec("V-10","blank indicator",gwac=expected(100,pu),bwac=expected(100,rate5(pu*0.96)))
# V-11
rec("V-11","qty skip",all_paths=expected(90,1.2),pathE=expected(1,1.2),owed_all=owed(expected(90,1.2),100.00),pathE_diff=round(100.00-expected(1,1.2),2))
# V-12
eA=expected(90,0.2845); eC=expected(90,0.2845,FEE_C); rec("V-12","two fees",import_A=eA,edit_C=eC,owedA=owed(eA,22.10),owedC=owed(eC,22.10))
# V-13
exp=36.24; newpaid=round(22.10+5.00,2)
rec("V-13","owed sign",new_paid=newpaid,A_diff=round(newpaid-exp,2),A_owed=round(max(newpaid-exp,0),2),B_diff=round(22.10-exp,2),B_owed=round(exp-newpaid,2))
rec("V-13b","overpaid",A_owed=round(max(40.00-exp,0),2),B_owed=round(exp-40.00,2))
# V-14
base=-90*0.2845; e=round(math.floor((base+FEE)*100)/100,2); rec("V-14","neg qty",base=base,expected=e,diff=round(-22.10-e,2),owed=round(e-(-22.10),2))
# V-16
rec("V-16","5dp first",code=expected(90,rate5(0.1522224)),naive=expected(90,0.1522224),c2=expected(90,rate5(0.1232246)),n2=expected(90,0.1232246),c3=expected(90,rate5(0.086888)),n3=expected(90,0.086888))
# V-17
rec("V-17","float boundary",prod=3*0.07,expected=expected(3,0.07))
# V-21
rec("V-21","generic source",B=expected(90,0.2845),A=expected(90,0.192),owedB=owed(expected(90,0.2845),25.00),owedA=owed(expected(90,0.192),25.00))
# Demo screen check
for r in [0.02978,0.02977,0.02979,0.0298]:
    print("demo 751291-02 rate",r,"expected",expected(90,r))
# U&C synthetic
e=expected(30,1.0); print("U&C synthetic: ladder expected",e,"U&C=35.00 -> no-fee reading min(",e,",35.00)=",min(e,35.00)," fee-on-U&C reading min(",e,",",round(35.00+FEE,2),")=",min(e,round(35.00+FEE,2)))
for vid,label,kw in rows: print(vid,label,kw)
