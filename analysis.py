"""P03 - Is the US getting value for its health spending? SQL peer benchmarking + regression with leave-one-country-out validation."""
import sys, os, re, numpy as np, pandas as pd, duckdb
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib.pyplot as plt, plotly.graph_objects as go
from kit import theme, dash, xl, readme
from sklearn.linear_model import LinearRegression
HERE=os.path.dirname(os.path.abspath(__file__)); SRC="OECD health expenditure and life expectancy, 6 countries 1970-2020 (seaborn-data 'healthexp'); 274 country-years"
sql=open(os.path.join(HERE,'queries.sql')).read().replace('{raw}',os.path.join(HERE,'data','healthexp_raw.csv'))
Q={m.group(1):m.group(2) for m in re.finditer(r"-- name: (\w+)\n(.*?)(?=\n-- name:|\Z)",sql,re.S)}
con=duckdb.connect(); Y=con.sql(Q['yearly']).df(); con.register('yearly_t',Y)
gap=con.sql(Q['us_gap']).df(); cpy=con.sql(Q['cost_per_year']).df()
for n,d in dict(yearly=Y,us_gap=gap,cost_per_year=cpy).items(): d.to_csv(os.path.join(HERE,'data',n+'.csv'),index=False)
last=gap.iloc[-1]; y19=Y[(Y.year==2019)&(Y.country=='USA')].iloc[0]; peers19=Y[(Y.year==2019)&(Y.country!='USA')]
div=gap[gap.le_gap_years<0].year.min(); le_us20=Y[(Y.year==2020)&(Y.country=='USA')].life_exp.iloc[0]
peer_cross=Y[Y.country!='USA'].groupby('year').life_exp.mean(); cross_year=int(peer_cross[peer_cross>=y19.life_exp].index.min())
print(f"US 2019 spend {y19.spend:.0f} vs peers {y19.peer_spend:.0f} ({y19.spend/y19.peer_spend:.1f}x); LE {y19.life_exp} vs {y19.peer_le}; divergence {div}; peers reached US-2019 LE in {cross_year}")
# ---------- ML: peer curve, life expectancy = a + b*ln(spend) + c*year, fitted on peers only ----------
P=Y[Y.country!='USA'].copy(); feats=lambda d: np.c_[np.log(d.spend),d.year]
lin=LinearRegression().fit(feats(P),P.life_exp)
# leave-one-country-out: fit on 4 peers, predict the 5th (honest out-of-sample check)
loco=[]
for c in P.country.unique():
    tr,te=P[P.country!=c],P[P.country==c]; m=LinearRegression().fit(feats(tr),tr.life_exp); err=np.sqrt(np.mean((m.predict(feats(te))-te.life_exp)**2)); loco.append((c,round(err,2)))
loco=pd.DataFrame(loco,columns=['country','rmse_years']); rmse=loco.rmse_years.mean()
U=Y[Y.country=='USA'].copy(); U['expected_le']=lin.predict(feats(U)); U['shortfall']=U.life_exp-U.expected_le
us19=U[U.year==2019].iloc[0]; print(f"Peer-curve model: LOCO RMSE {rmse:.2f} yrs; US 2019 expected {us19.expected_le:.1f} actual {us19.life_exp} shortfall {us19.shortfall:.1f}; elasticity b={lin.coef_[0]:.2f} yrs per ln$ ")
U[['year','spend','life_exp','expected_le','shortfall']].round(2).to_csv(os.path.join(HERE,'data','us_vs_peer_model.csv'),index=False)
# ---------- charts ----------
cols={'USA':theme.RED,'Japan':theme.NAVY,'Germany':theme.BLUE,'France':theme.SKY,'Canada':theme.TEAL,'UK':theme.GREY}
fig,ax=plt.subplots(figsize=(8.5,5))
for c,g in Y.groupby('country'): ax.plot(g.year,g.spend,color=cols[c],lw=3 if c=='USA' else 1.8,label=c)
for c,g in Y.groupby('country'): ax.text(2020.6,g.spend.iloc[-1],c,color=cols[c],fontsize=9,va='center',fontweight='bold' if c=='USA' else 'normal')
ax.set_xlim(1970,2027); ax.set_ylabel("Health spending per person (US$, PPP)")
theme.titled(fig,f"The US spent {y19.spend/y19.peer_spend:.1f}x the peer average per person in 2019, and has run near 2x since 1990","Health spending per capita, 1970-2020",SRC); theme.save(fig,os.path.join(HERE,'charts','01_spending_trend.png'))
fig,ax=plt.subplots(figsize=(8.5,5))
for c,g in Y.groupby('country'): ax.plot(g.spend,g.life_exp,color=cols[c],lw=3 if c=='USA' else 1.8,label=c)
ax.set_xlabel("Health spending per person (US$)"); ax.set_ylabel("Life expectancy at birth (years)"); ax.legend(ncol=3,loc='lower right',fontsize=8)
theme.titled(fig,"Peers gained years of life as spending rose; the US spent far more and gained far less","Each line traces one country, 1970-2020 (up and to the right is better)",SRC); theme.save(fig,os.path.join(HERE,'charts','02_value_curve.png'))
fig,ax=plt.subplots(figsize=(8.5,4.6)); ax.fill_between(gap.year,gap.le_gap_years,0,where=gap.le_gap_years<0,color=theme.RED,alpha=.25); ax.plot(gap.year,gap.le_gap_years,color=theme.RED,lw=2.4); ax.axhline(0,color=theme.NAVY,lw=1)
ax.set_ylabel("US life expectancy minus peer average (years)")
theme.titled(fig,f"The US life-expectancy gap to peers grew from under 1 year in the 1970s to {abs(last.le_gap_years):.1f} years in 2020","US life expectancy gap vs the average of Canada, France, Germany, Japan, UK",SRC); theme.save(fig,os.path.join(HERE,'charts','03_life_expectancy_gap.png'))
fig,ax=plt.subplots(figsize=(8.5,4.6)); ax.plot(U.year,U.expected_le,color=theme.BLUE,lw=2.2,ls='--',label='Expected from peer spending curve'); ax.plot(U.year,U.life_exp,color=theme.RED,lw=2.6,label='Actual US')
ax.legend(loc='lower right'); ax.set_ylabel("Life expectancy (years)")
theme.titled(fig,f"Given what it spends, the US is about {abs(us19.shortfall):.0f} years behind the life expectancy a peer-trained model expects","Regression trained on peers only; extrapolates beyond peer spending levels, so read as indicative",SRC); theme.save(fig,os.path.join(HERE,'charts','04_peer_model_gap.png'))
# ---------- dashboard ----------
f1=go.Figure([go.Scatter(x=g.year,y=g.spend,name=c,line=dict(color=cols[c],width=4 if c=='USA' else 2)) for c,g in Y.groupby('country')]); f1.update_yaxes(title="US$ per person")
f2=go.Figure([go.Scatter(x=g.spend,y=g.life_exp,name=c,mode='lines',line=dict(color=cols[c],width=4 if c=='USA' else 2)) for c,g in Y.groupby('country')]); f2.update_xaxes(title="Spending per person (US$)"); f2.update_yaxes(title="Life expectancy (years)")
f3=go.Figure(go.Scatter(x=gap.year,y=gap.le_gap_years,fill='tozeroy',line=dict(color=theme.RED))); f3.update_yaxes(title="Years vs peer average")
f4=go.Figure([go.Scatter(x=U.year,y=U.expected_le,name='Expected (peer curve)',line=dict(color=theme.BLUE,dash='dash')),go.Scatter(x=U.year,y=U.life_exp,name='Actual US',line=dict(color=theme.RED))]); f4.update_yaxes(title="Life expectancy")
dash.page(os.path.join(HERE,'dashboard.html'),"Is the US Getting Value for Its Health Spending?",
 f"In 2019 the US spent {y19.spend/y19.peer_spend:.1f}x the peer average per person yet had {abs(y19.life_exp-y19.peer_le):.1f} years lower life expectancy. Peers reached the US 2019 level around {cross_year}.",
 [("US spending vs peers (2019)",f"{y19.spend/y19.peer_spend:.1f}x","per person"),("Life-expectancy gap (2019)",f"-{abs(y19.life_exp-y19.peer_le):.1f} yrs","US vs peer average"),("Gap in 2020",f"-{abs(last.le_gap_years):.1f} yrs","includes COVID-19 effect"),("Model error (leave-one-out)",f"{rmse:.1f} yrs","peer-curve regression")],
 [("US spending pulled away from peers",f1,1),("Peers converted spending into years of life more efficiently",f2,1),("The US life-expectancy gap to peers widened steadily",f3,1),("US actual vs peer-curve expectation",f4,1)],
 ["Benchmark spending by outcome, not by level: more spending did not buy more life expectancy.","Direct reform effort at the drivers of poor value: prices, administration and access, not total budget.","Track a standing peer scorecard (spend ratio and years-of-life gap) for the executive team.","Treat the model gap as indicative: only six countries, and the US lies outside the peers' spending range."],SRC)
# ---------- Excel ----------
C=cpy.copy(); n=len(Y)
xl.build(os.path.join(HERE,'excel','P03_Executive_Dashboard.xlsx'),"Health spending value benchmark","Formula-driven KPIs over the country-year table.",
 [("US spend vs peers, 2019 (x)",f'=SUMIFS(Data!C2:C{n+1},Data!A2:A{n+1},2019,Data!B2:B{n+1},"USA")/SUMIFS(Data!F2:F{n+1},Data!A2:A{n+1},2019,Data!B2:B{n+1},"USA")',"0.0"),
  ("US life expectancy, 2019",f'=SUMIFS(Data!D2:D{n+1},Data!A2:A{n+1},2019,Data!B2:B{n+1},"USA")',"0.0"),
  ("Peer life expectancy, 2019",f'=SUMIFS(Data!G2:G{n+1},Data!A2:A{n+1},2019,Data!B2:B{n+1},"USA")',"0.0"),
  ("Max US shortfall (years)",f'=-MIN(US_gap!C2:C{len(gap)+1})',"0.0"),("Country-years analysed",f"=COUNTA(Data!A2:A{n+1})","0")],
 {"Data":Y[['year','country','spend','life_exp','decade','peer_spend','peer_le']],"US_gap":gap,"Cost_per_year":C},
 [dict(table="US_gap",type="line",cat="year",vals=["le_gap_years"],title="US life-expectancy gap vs peers (years)",anchor="B10",w=620,h=320),
  dict(table="Cost_per_year",type="bar",cat="country",vals=["extra_dollars_per_year_gained"],title="Extra spend per life-year gained since first year (US$)",anchor="J10",w=520,h=320)],
 ["Benchmark by outcome, not by spending level.","Target the drivers of poor value: prices, administration, access.","Track a standing peer scorecard."],SRC)
xl.pivot_workbook(os.path.join(HERE,'excel','P03_Pivot_Analysis.xlsx'),Y[['decade','country','spend','life_exp']],[
  dict(name="Average spend by country and decade",rows=["country"],cols=["decade"],data=[("spend","avg")],row=0,col=0),
  dict(name="Average life expectancy by country and decade",rows=["country"],cols=["decade"],data=[("life_exp","avg")],row=12,col=0)])
readme.write(os.path.join(HERE,'README.md'),"Is the US getting value for its health spending?",
 f"**No. The US spent {y19.spend/y19.peer_spend:.1f}x the peer average per person in 2019 (${y19.spend:,.0f} vs ${y19.peer_spend:,.0f}) yet had {abs(y19.life_exp-y19.peer_le):.1f} fewer years of life expectancy.** Peers reached the US 2019 level around {cross_year}.",
 [f"**US spending pulled ahead and stayed about 2x peers since 1990.** US spending per person grew from ${Y[(Y.year==1970)&(Y.country=='USA')].spend.iloc[0]:,.0f} (1970) to ${y19.spend:,.0f} (2019).",
  f"**The outcome gap widened.** US life expectancy was already below the peer average in 1970 (-0.8 years) and the shortfall grew to {abs(last.le_gap_years):.1f} years in 2020 (partly COVID-19).",
  f"**Spending bought less.** A regression trained only on peer countries expects roughly {us19.expected_le:.0f} years for the US in 2019 given its spending; the actual figure was {us19.life_exp}. Out-of-sample error for peers (leave-one-country-out) was {rmse:.1f} years.",
  f"**Cost per year gained.** Since 1970 the US added about ${int(cpy.set_index('country').extra_dollars_per_year_gained['USA']):,} of annual spending per life-year gained vs ${int(cpy.set_index('country').extra_dollars_per_year_gained.drop('USA').median()):,} for the median peer (crude, ignores inflation)."],
 ["Benchmark health spending against outcomes, not against last year's budget.","Focus reform on the drivers of poor value: prices, administration and access.","Track a standing peer scorecard.","Treat the model result as indicative: six countries, and US spending lies outside the peers' range."],
 "1. Load 274 country-years and compute peer averages with SQL window functions (`queries.sql`).\n2. Measure the US spend ratio and life-expectancy gap by year; find when the gap opened.\n3. Fit a regression of life expectancy on log spending and year using peers only, validate it leaving one country out at a time, then compare the US with its expected value (see `ML_EXPLAINED.md`).",
 SRC,[("analysis.py","Pipeline: SQL + regression"),("queries.sql","Three SQL queries"),("ML_EXPLAINED.md","Plain-English ML guide + interview Q&A"),("dashboard.html","Interactive dashboard"),("charts/","Four consulting-style charts"),("excel/","Formula dashboard + native PivotTables"),("data/","Query outputs")],
 "pip install pandas matplotlib plotly xlsxwriter duckdb scikit-learn\npython analysis.py",
 caveat="Six wealthy countries only. Life expectancy depends on many things beyond health spending (diet, income inequality, violence, drug deaths), so the gap is not attributable to the health system alone. 2020 includes COVID-19.")
print("DONE")
