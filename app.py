import streamlit as st
import pandas as pd
import plotly.express as px
from risk_model import calculate_z_score, fetch_company_data_router
from llm_service import generate_ai_report

st.set_page_config(page_title="全球市场智能金融风控预警平台", layout="wide")
st.title("📊 跨市场企业金融健康度评估与 AI 风控预警")

st.sidebar.header("⚙️ 资产与模型控制面板")

# ================= 新增跨市场路由切换 =================
market_type = st.sidebar.radio("🌐 选择交易市场", ["A股 (人民币)", "美股 (美元)"])
currency = "万人民币" if market_type == "A股 (人民币)" else "万美元"

if market_type == "A股 (人民币)":
    stock_code = st.sidebar.text_input("输入 A 股代码（如 600519、000001）", value="600519")
    market_flag = "A股"
else:
    stock_code = st.sidebar.text_input("输入美股代码（如 AAPL、TSLA、MSFT）", value="AAPL")
    market_flag = "美股"
# =======================================================

st.sidebar.markdown("---")
st.sidebar.subheader("🧠 智能简报引擎设置")
model_choice = st.sidebar.selectbox("选择底层 AI 模型", ["DeepSeek", "OpenAI (ChatGPT)"])
api_key = st.sidebar.text_input(f"请输入 {model_choice} API Key（选填）", type="password")

with st.spinner(f"正在直连 {market_flag} 交易所获取最新财报..."):
    data = fetch_company_data_router(stock_code, market_type=market_flag)

if data["is_live"]:
    st.success(f"🟢 **数据源直连成功**：当前界面展示为【{market_flag}】最新真实财报数据。")
else:
    st.warning("🟡 **网络直连受阻 / 演示模式**：已触发系统兜底机制，当前展示为算法生成的【模拟演示数据】，仅供系统交互预览。")

z_val, status, level = calculate_z_score(
    data["营运资金"], data["资产总额"], data["留存收益"], 
    data["息税前利润(EBIT)"], data["股票总市值"], data["负债总额"], data["营业收入"]
)

st.subheader(f"评估标的：{data['企业名称']}")

col1, col2, col3 = st.columns(3)
col1.metric("Altman Z-Score 得分", z_val)
col2.metric("财务状况评估", status)
col3.metric("综合风险等级", level)

st.markdown("---")

c1, c2 = st.columns(2)
with c1:
    st.subheader(f"📈 财报核心数据比对 ({currency})")
    fig = px.bar(
        x=["营运资金", "留存收益", "EBIT", "营业收入", "负债总额"], 
        y=[data["营运资金"], data["留存收益"], data["息税前利润(EBIT)"], data["营业收入"], data["负债总额"]],
        labels={'x':'财务指标', 'y':f'金额 ({currency})'}
    )
    st.plotly_chart(fig, width='stretch')

with c2:
    st.subheader(f"🤖 {model_choice} 生成风控简报")
    metrics_summary = f"资产:{data['资产总额']}{currency}, 负债:{data['负债总额']}{currency}, 营运资金:{data['营运资金']}{currency}"
    ai_report = generate_ai_report(data["企业名称"], z_val, status, level, metrics_summary, api_key=api_key, model_choice=model_choice)
    st.info(ai_report)