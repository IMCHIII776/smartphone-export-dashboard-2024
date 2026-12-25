from pathlib import Path
import json
import pandas as pd
import altair as alt
import streamlit as st

st.set_page_config(page_title='中国智能手机出口观察',layout='wide')
base=Path(__file__).resolve().parent/'data/processed'
d=pd.read_csv(base/'monthly.csv',parse_dates=['date'])
a=pd.read_csv(base/'annual.csv')
audit=json.loads((base/'quality.json').read_text(encoding='utf8'))
d['月份']=d.date.dt.month
teal='#00796F'
st.html("""<style>
.stMainBlockContainer{max-width:1280px;padding-top:3rem}
[data-testid=stMetric]{background:#f1f7f6;border-radius:12px;padding:12px 16px;border-top:3px solid #008579;color:#113638}
[data-testid=stMetric] *{color:#113638!important}
h1,h2,h3{letter-spacing:-.025em}
</style>""")
st.markdown('**2024　 /　 中国出口　 /　 HS 851713**')
st.title('智能手机海外市场观察')
st.caption('跨境小包试销选品　·　中国报告的五国货物出口，金额以美元计　·　海关数据涵盖多种渠道，无法单独识别电商订单')
choices=a.market.tolist()
left,right=st.columns([3,2])
selected=left.multiselect('目的市场',choices,default=choices)
lo,hi=right.slider('月份范围（月度分析）',1,12,(1,12))
if not selected:
    st.info('请至少选择一个市场。')
    st.stop()
x=d[d.market.isin(selected)&d['月份'].between(lo,hi)].copy()
y=a[a.market.isin(selected)].copy()
s=x.groupby('market',as_index=False)[['usd','qty','kg']].sum().sort_values('usd',ascending=False)
s['金额占比']=s.usd/s.usd.sum()
s['美元/台']=s.usd/s.qty
s['克/台']=1000*s.kg/s.qty
s['出口额（亿美元）']=s.usd/1e8
s['出口量（万台）']=s.qty/1e4
s=s.rename(columns={'market':'市场'})
st.caption(f'当前范围　{len(selected)} 个市场 · {lo}—{hi} 月 · {len(x)} 条月度出口记录')
for card,label,value in zip(st.columns(3),['出口额 · 亿美元','出口量 · 万台','出口单位价值 · 美元/台'],
    [x.usd.sum()/1e8,x.qty.sum()/1e4,x.usd.sum()/x.qty.sum()]):
    card.metric(label,f'{value:,.2f}')
overview,trend,product,shipping,decision,quality=st.tabs(['市场排名','月度变化','全年选品与市场背景','小包重量试算','经营建议','数据质量'])
def bars(df,key):
    chart=alt.Chart(df).mark_bar(color=teal,cornerRadiusEnd=4,size=23).encode(
        y=alt.Y('市场:N',sort='-x',title=None),
        x=alt.X(key+':Q',title=key),
        tooltip=['市场:N',alt.Tooltip(key+':Q',format=',.2f')])
    st.altair_chart(chart.properties(height=max(105,44*len(df))),width='stretch')
with overview:
    metric=st.radio('排名指标',['出口额（亿美元）','出口量（万台）','美元/台'],horizontal=True)
    bars(s,metric)
    top=s.nlargest(1,metric).iloc[0]
    st.write(f"按{metric}排序，{top['市场']}居首，数值为 {top[metric]:,.2f}。")
    st.dataframe(s[['市场','出口额（亿美元）','出口量（万台）','金额占比','美元/台','克/台']].assign(金额占比=s['金额占比'].map('{:.2%}'.format)).round(2),hide_index=True,width='stretch')
    st.caption('金额占比以筛选范围内的出口额为分母。美元/台与克/台分别用总金额、总净重换算后除以总台数。净重不含包材，无法据此计算邮费。')
    st.download_button('下载筛选后的明细',x.to_csv(index=False).encode('utf-8-sig'),'filtered.csv','text/csv')
with trend:
    field=st.radio('趋势指标',['出口额（亿美元）','出口量（万台）','美元/台'],horizontal=True)
    split=st.checkbox('按市场分线',value=True)
    t=x.groupby(['月份','market'] if split else ['月份'],as_index=False)[['usd','qty']].sum()
    if not split:
        t['market']='合计'
    t['出口额（亿美元）']=t.usd/1e8
    t['出口量（万台）']=t.qty/1e4
    t['美元/台']=t.usd/t.qty
    t=t.rename(columns={'market':'市场'})
    chart=alt.Chart(t).mark_line(point=True,strokeWidth=2.6).encode(
        x=alt.X('月份:O',axis=alt.Axis(labelAngle=0)),y=alt.Y(field+':Q',title=field),
        color=alt.Color('市场:N',legend=alt.Legend(orient='bottom')),
        tooltip=['月份:O','市场:N',alt.Tooltip(field+':Q',format=',.2f')])
    st.altair_chart(chart.properties(height=310),width='stretch')
    peak=t.loc[t[field].idxmax()]
    st.write(f"图中最高点为{peak['市场']} {peak['月份']} 月，{field}为 {peak[field]:,.2f}。")
    st.caption('仅覆盖 2024 年。判断是否存在稳定旺季还需跨年对照。')
with product:
    st.subheader('两个品类如何取舍')
    st.caption('本页使用所选市场的 2024 全年数据。对照品类只有年度记录，月份滑块仅影响顶部指标、市场排名、月度变化和小包重量试算。')
    share=y.usd.sum()/(y.usd.sum()+y.other_usd.sum())
    st.write(f'智能手机占两类合计出口额的 **{share:.2%}**。HS 851714 包含其他蜂窝或无线网络电话。')
    c=pd.DataFrame({'市场':y.market,'智能手机（百万美元）':y.usd/1e6,'其他电话（百万美元）':y.other_usd/1e6,'智能手机（万台）':y.qty/1e4,'其他电话（万台）':y.other_qty/1e4,'智能手机金额占比':y.smartphone_share.map('{:.2%}'.format)})
    st.dataframe(c.round(2),hide_index=True,width='stretch')
    st.subheader('考虑市场人口后，排名有何变化？')
    z=pd.DataFrame({'市场':y.market,'每千人对应出口台数':y.units_per_1000,'人口（万人）':y.population/1e4,'人均 GDP（美元）':y.gdp_pc,'美元/台':y.usd_unit}).sort_values('每千人对应出口台数',ascending=False)
    bars(z,'每千人对应出口台数')
    st.dataframe(z.round(2),hide_index=True,width='stretch')
    st.caption('全年出口台数 ÷ 目的国人口 × 1,000。该值受转口、库存和渠道影响，不能解读为消费者购买率。人均 GDP 仅用于描述经济背景。')
    st.download_button('下载年度比较表',y.to_csv(index=False).encode('utf-8-sig'),'annual.csv','text/csv')
with shipping:
    st.subheader('一台手机加上包装，离目标重量还有多远？')
    st.caption('按所选市场与月份计算。每包一台，单台净重取该市场出口总净重 ÷ 总台数。包装和目标重量均为可调的演示假设。')
    pack_col, limit_col = st.columns(2)
    pack = pack_col.number_input('每包额外包装重量（克）', 0, 2000, 200, 10)
    limit = limit_col.number_input('自定目标重量（克）', 1, 5000, 500, 10)
    parcel = s[['市场','克/台']].rename(columns={'克/台':'平均净重（克）'}).copy()
    parcel['试算包重（克）'] = parcel['平均净重（克）'] + pack
    parcel['剩余重量（克）'] = limit - parcel['试算包重（克）']
    parcel['结果'] = parcel['剩余重量（克）'].map(lambda r: '高于目标' if r < 0 else '目标以内')
    st.dataframe(parcel.round(2),hide_index=True,width='stretch')
    over = parcel.loc[parcel['剩余重量（克）'] < 0, '市场'].tolist()
    if over:
        st.write(f"按本次假设，{'、'.join(over)}的试算包重超过 {limit} 克。先称量实际机型和包材，再比较减重方案及渠道报价。")
    else:
        st.write('各市场的平均值都在目标以内。试寄前仍应抽检不同机型，尤其是接近目标的组合。')
    st.info('原表缺少可用的包裹毛重、尺寸与运费。市场均值会受机型组合影响，试算不能代替实测包重、物流计费重或承运商报价。')
with decision:
    st.subheader('先验证美国和日本的智能手机业务')
    st.caption('固定复盘五国 2024 全年数据，独立于上方筛选。')
    annual = a.set_index('partnerISO')
    us, jp, au, de, fr = (annual.loc[k] for k in ['USA','JPN','AUS','DEU','FRA'])
    total = a.usd.sum()
    autumn = d[d['月份'].between(9,11)].groupby('partnerISO').usd.sum() / annual.usd
    monthly = d.groupby('月份').usd.sum()
    st.markdown(f"""**01　首轮试销以智能手机为主**  
智能手机占五国两类电话出口额的 {total/(total+a.other_usd.sum()):.2%}。德国其他无线电话出口约 {de.other_qty/1e4:.0f} 万台，智能手机约 {de.qty/1e4:.0f} 万台。若目标是走量，可先核实前者的用途和销售渠道，再决定是否增加该品类。

**02　美国看规模，日本验证产品组合**  
美国占五国智能手机出口额的 {us.usd/total:.2%}，日本占 {jp.usd/total:.2%}。日本每台出口价值约 {jp.usd_unit:.0f} 美元，美国约 {us.usd_unit:.0f} 美元。可用同款机型小批量试销，比较扣除采购、平台费、运费和退货等成本后的单台贡献。澳大利亚和日本每千人对应出口量分别约为 {au.units_per_1000:.0f} 台和 {jp.units_per_1000:.0f} 台，可把澳大利亚作为小规模对照。

**03　备货时间分市场制定**  
五国 {monthly.idxmax()} 月合计出口额最高，约 {monthly.max()/1e8:.2f} 亿美元。德国 9—11 月占全年 {autumn['DEU']:.2%}，法国为 {autumn['FRA']:.2%}。可提前向德国渠道核对采购计划，法国按实际订单滚动补货。先补充其他年份再扩大库存。

**04　物流报价要用实测包裹**  
五国平均单台净重约 {a.kg.sum()*1000/a.qty.sum():.0f} 克。美国平均约 {us.kg*1000/us.qty:.0f} 克，日本约 {jp.kg*1000/jp.qty:.0f} 克。可在“小包重量试算”里对比包装方案。试寄时记录打包后的重量、尺寸、目的地、渠道报价和实际签收时长，再评估小包成本。""")
    st.info('海关数据覆盖多种贸易渠道。结论用于筛选试销方向，不能识别具体品牌、终端零售价或电商利润。')
with quality:
    st.subheader(f"从 {audit['原始行数']} 行原始记录到 {audit['出口有效行']} 行月度出口")
    st.json(audit)
    st.write('筛选中国出口、H6、851713、2024 年及汇总运输与海关口径。数量单位 5 表示件。完全重复行去重，冲突记录、核心值异常和月份不完整时停止生成。进口记录保留在原文件。')
    st.write('出口金额、台数和净重是核心数值。毛重为零或缺失时按不可用处理，保留这些行用于分析出口，避免把零当作真实包重。')
    st.write('先汇总到国家和年份，按伙伴代码匹配年度对照品类，再按 ISO 三位代码和年份关联世界银行数据，避免把年度数值重复加总。')
    st.markdown('[UN Comtrade](https://comtrade.un.org/en/trade-statistics)　·　[世界银行人口](https://data.worldbank.org/indicator/SP.POP.TOTL)　·　[人均 GDP](https://data.worldbank.org/indicator/NY.GDP.PCAP.CD)')

