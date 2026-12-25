from pathlib import Path
import json
import pandas as pd
import altair as alt
import streamlit as st

import calendar
import runpy

st.set_page_config(layout='wide',initial_sidebar_state='collapsed')
if st.sidebar.toggle('Chinese / 中文', key='language'):
    runpy.run_path(str(Path(__file__).with_name('chinese.py')))
    st.stop()

st.set_page_config(page_title='China Smartphone Exports',layout='wide')
base=Path(__file__).resolve().parent/'data/processed'
d=pd.read_csv(base/'monthly.csv',parse_dates=['date'])
a=pd.read_csv(base/'annual.csv')
audit=json.loads((base/'quality.json').read_text(encoding='utf8'))
markets={'USA':'United States','JPN':'Japan','AUS':'Australia','DEU':'Germany','FRA':'France'}
for frame in (a,d):
    frame['market']=frame.partnerISO.map(markets)
d['Month']=d.date.dt.month
teal='#00796F'
st.html("""<style>
.stMainBlockContainer{max-width:1280px;padding-top:3rem}
[data-testid=stMetric]{background:#f1f7f6;border-radius:12px;padding:12px 16px;border-top:3px solid #008579;color:#113638}
[data-testid=stMetric] *{color:#113638!important}
h1,h2,h3{letter-spacing:-.025em}
</style>""")
st.markdown('**2024   /   CHINA EXPORTS   /   HS 851713**')
st.title('China’s smartphone export markets')
st.caption('Five destinations · Trade values in USD · Customs data cover all sales channels, including wholesale.')
choices=a.market.tolist()
left,right=st.columns([3,2])
selected=left.multiselect('Destination markets',choices,default=choices)
lo,hi=right.slider('Month range',1,12,(1,12))
if not selected:
    st.info('Select at least one market.')
    st.stop()
x=d[d.market.isin(selected)&d['Month'].between(lo,hi)].copy()
y=a[a.market.isin(selected)].copy()
s=x.groupby('market',as_index=False)[['usd','qty','kg']].sum().sort_values('usd',ascending=False)
s['Share']=s.usd/s.usd.sum()
s['USD per unit']=s.usd/s.qty
s['Grams per unit']=1000*s.kg/s.qty
s['Export value (USD bn)']=s.usd/1e9
s['Units (millions)']=s.qty/1e6
s=s.rename(columns={'market':'Market'})
st.caption(f'{len(selected)} {"market" if len(selected)==1 else "markets"} · {calendar.month_abbr[lo]} to {calendar.month_abbr[hi]} 2024 · {len(x)} monthly records')
for card,label,value in zip(st.columns(3),['Export value (USD bn)','Units exported (millions)','Unit value (USD)'],
    [x.usd.sum()/1e9,x.qty.sum()/1e6,x.usd.sum()/x.qty.sum()]):
    card.metric(label,f'{value:,.2f}')
overview,trend,product,shipping,decision,quality=st.tabs(['Markets','Monthly trends','Product mix','Parcel weight','Recommendations','Data quality'])
def bars(df,key):
    chart=alt.Chart(df).mark_bar(color=teal,cornerRadiusEnd=4,size=23).encode(
        y=alt.Y('Market:N',sort='-x',title=None),
        x=alt.X(key+':Q',title=key),
        tooltip=['Market:N',alt.Tooltip(key+':Q',format=',.2f')])
    st.altair_chart(chart.properties(height=max(105,44*len(df))),width='stretch')
with overview:
    metric=st.radio('Rank by',['Export value (USD bn)','Units (millions)','USD per unit'],horizontal=True)
    bars(s,metric)
    top=s.nlargest(1,metric).iloc[0]
    st.write(f"{top['Market']} ranks first by {metric} at {top[metric]:,.2f}.")
    st.dataframe(s[['Market','Export value (USD bn)','Units (millions)','Share','USD per unit','Grams per unit']].assign(Share=s['Share'].map('{:.2%}'.format)).round(2),hide_index=True,width='stretch')
    st.caption('Shares use the selected markets and months. Unit value and net weight per phone equal total value and total net weight divided by units exported.')
    st.download_button('Download monthly data (CSV)',x.to_csv(index=False).encode('utf-8-sig'),'filtered.csv','text/csv')
with trend:
    field=st.radio('Measure',['Export value (USD bn)','Units (millions)','USD per unit'],horizontal=True)
    split=st.checkbox('Show each market separately',value=True)
    t=x.groupby(['Month','market'] if split else ['Month'],as_index=False)[['usd','qty']].sum()
    if not split:
        t['market']='All markets'
    t['Export value (USD bn)']=t.usd/1e9
    t['Units (millions)']=t.qty/1e6
    t['USD per unit']=t.usd/t.qty
    t=t.rename(columns={'market':'Market'})
    chart=alt.Chart(t).mark_line(point=True,strokeWidth=2.6).encode(
        x=alt.X('Month:O',axis=alt.Axis(labelAngle=0)),y=alt.Y(field+':Q',title=field),
        color=alt.Color('Market:N',legend=alt.Legend(orient='bottom')),
        tooltip=['Month:O','Market:N',alt.Tooltip(field+':Q',format=',.2f')])
    st.altair_chart(chart.properties(height=310),width='stretch')
    peak=t.loc[t[field].idxmax()]
    st.write(f"Peak · {peak['Market']} · {calendar.month_name[int(peak['Month'])]} · {field} = {peak[field]:,.2f}")
    st.caption('A single year cannot establish recurring seasonality.')
with product:
    st.subheader('Smartphones vs. other wireless phones')
    st.caption('Full-year 2024 figures for the selected markets. Only annual data are available for the comparison category.')
    share=y.usd.sum()/(y.usd.sum()+y.other_usd.sum())
    st.write(f'Smartphones account for **{share:.2%}** of combined export value. Other phones include cellular and wireless handsets under HS 851714.')
    c=pd.DataFrame({'Market':y.market,'Smartphones (USD m)':y.usd/1e6,'Others (USD m)':y.other_usd/1e6,'Smartphones (m units)':y.qty/1e6,'Others (m units)':y.other_qty/1e6,'Smartphone share':y.smartphone_share.map('{:.2%}'.format)})
    st.dataframe(c.round(2),hide_index=True,width='stretch')
    st.subheader('Exports relative to population')
    z=pd.DataFrame({'Market':y.market,'Units per 1,000 people':y.units_per_1000,'Population (m)':y.population/1e6,'GDP per capita (USD)':y.gdp_pc,'USD per unit':y.usd_unit}).sort_values('Units per 1,000 people',ascending=False)
    bars(z,'Units per 1,000 people')
    st.dataframe(z.round(2),hide_index=True,width='stretch')
    st.caption('Units per 1,000 people measure shipment intensity. Re-exports and inventories limit what we can infer about consumer purchases. GDP per capita provides context.')
    st.download_button('Download annual data (CSV)',y.to_csv(index=False).encode('utf-8-sig'),'annual.csv','text/csv')
with shipping:
    st.subheader('How much room is left for packaging?')
    st.caption('One phone per parcel. Estimates use average net weight for the selected period. Adjust both assumptions below.')
    pack_col, limit_col = st.columns(2)
    pack = pack_col.number_input('Packaging per parcel (g)', 0, 2000, 200, 10)
    limit = limit_col.number_input('Target parcel weight (g)', 1, 5000, 500, 10)
    parcel = s[['Market','Grams per unit']].rename(columns={'Grams per unit':'Mean net weight (g)'}).copy()
    parcel['Estimated weight (g)'] = parcel['Mean net weight (g)'] + pack
    parcel['Allowance left (g)'] = limit - parcel['Estimated weight (g)']
    parcel['Status'] = parcel['Allowance left (g)'].map(lambda r: 'Over target' if r < 0 else 'Within target')
    st.dataframe(parcel.round(2),hide_index=True,width='stretch')
    over = parcel.loc[parcel['Allowance left (g)'] < 0, 'Market'].tolist()
    if over:
        st.write(f"Estimates above {limit} g include {', '.join(over)}. Weigh the actual models and packaging before comparing quotes.")
    else:
        st.write('All averages are within target. Weigh individual models close to the threshold.')
    st.info('Gross weights, dimensions and freight charges are unavailable. These estimates depend on model mix and cannot establish billable weight or shipping costs.')
with decision:
    st.subheader('Pilot smartphones in the US and Japan')
    st.caption('These recommendations use all five markets for 2024, regardless of the filters above.')
    annual = a.set_index('partnerISO')
    us, jp, au, de, fr = (annual.loc[k] for k in ['USA','JPN','AUS','DEU','FRA'])
    total = a.usd.sum()
    autumn = d[d['Month'].between(9,11)].groupby('partnerISO').usd.sum() / annual.usd
    monthly = d.groupby('Month').usd.sum()
    st.markdown(f"""**Start with smartphones**  
Smartphones account for {total/(total+a.other_usd.sum()):.2%} of export value across the two categories. Germany received {de.other_qty/1e6:.2f} million other wireless phones and {de.qty/1e6:.2f} million smartphones. Check buyer needs and margins before expanding the range.

**Compare identical models**  
The US accounts for {us.usd/total:.2%} of export value and Japan for {jp.usd/total:.2%}. Unit values average USD {us.usd_unit:.2f} and USD {jp.usd_unit:.2f}, respectively. Compare margins after shipping, fees and returns. Australia is a useful smaller test market at {au.units_per_1000:.0f} units per 1,000 residents versus {jp.units_per_1000:.0f} in Japan.

**Time inventory by market**  
Exports peaked in {calendar.month_name[int(monthly.idxmax())]} at USD {monthly.max()/1e9:.2f} billion. September to November accounted for {autumn['DEU']:.2%} of annual value in Germany and {autumn['FRA']:.2%} in France. Confirm German orders early and replenish France as orders arrive.

**Measure packed parcels**  
Average net weight was {a.kg.sum()*1000/a.qty.sum():.0f} g per phone, with {us.kg*1000/us.qty:.0f} g in the US and {jp.kg*1000/jp.qty:.0f} g in Japan. Compare actual dimensions, carrier quotes and delivery times before scaling.""")
    st.info('Customs data cannot isolate online orders, brands, retail prices or profit.')
with quality:
    labels={'原始行数':'Source rows','进口行数':'Imports excluded','完全重复行':'Exact duplicates','出口有效行':'Valid export rows','出口缺失月份':'Missing market months','出口核心字段缺失':'Missing core values','出口毛重缺失或非正行数':'Unusable gross weights','年度匹配市场':'Matched markets','五国出口额 USD':'Export value (USD)','出口台数':'Units exported'}
    audit={labels[k]:v for k,v in audit.items()}
    st.subheader(f"From {audit['Source rows']} records to {audit['Valid export rows']} monthly exports")
    st.json(audit)
    st.write('We selected Chinese exports under HS 851713 in 2024 across all transport modes. The pipeline removes exact duplicates and rejects conflicting records, invalid values and missing months.')
    st.write('Value, units and net weight are complete. Zero or missing gross weights are unusable for parcel estimates.')
    st.write('We aggregate by market and year before joining annual trade data by partner code and World Bank indicators by ISO code and year.')
    st.markdown('[UN Comtrade](https://comtrade.un.org/en/trade-statistics) · [World Bank population](https://data.worldbank.org/indicator/SP.POP.TOTL) · [GDP per capita](https://data.worldbank.org/indicator/NY.GDP.PCAP.CD)')

