import streamlit as st
import pandas as pd
import numpy as np
import scipy.stats as stats
import plotly.express as px
import plotly.graph_objects as go
import io

# ==========================================
# 1. UI 设计与页面配置
# ==========================================
st.set_page_config(page_title="FRM-相关性建模综合系统", layout="wide")

# 自定义高级 UI CSS，包含渐变蓝色的开发者签名
custom_css = """
<style>
    .main-title {
        font-size: 40px;
        font-weight: 800;
        color: #2C3E50;
        text-align: center;
        margin-bottom: 5px;
        font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
    }
    .developer-tag {
        background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
        color: white;
        padding: 8px 20px;
        border-radius: 8px;
        font-weight: 600;
        font-size: 16px;
        text-align: center;
        width: fit-content;
        margin: 0 auto 30px auto;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        letter-spacing: 1px;
    }
    .section-header {
        color: #1e3c72;
        border-bottom: 2px solid #2a5298;
        padding-bottom: 5px;
        margin-top: 20px;
    }
</style>
"""
st.markdown(custom_css, unsafe_allow_html=True)

# 页面标题
st.markdown('<div class="main-title">FRM-相关性建模 (Correlation Modeling)综合系统</div>', unsafe_allow_html=True)
st.markdown('<div class="developer-tag">DEVELOPER：YANG_XIN_PM</div>', unsafe_allow_html=True)

# ==========================================
# 🔒 访问权限控制 (密码保护)
# ==========================================
if 'authenticated' not in st.session_state:
    st.session_state['authenticated'] = False

if not st.session_state['authenticated']:
    st.markdown("<h3 style='text-align: center; color: #1e3c72; margin-top: 20px;'>🔒 请输入系统密码</h3>",
                unsafe_allow_html=True)

    # 居中显示密码输入框
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        pwd = st.text_input("Password", type="password", label_visibility="collapsed",
                            placeholder="在此输入密码以解锁系统...")
        if st.button("🔑 验证进入 (Login)", use_container_width=True):
            if pwd == "026045":
                st.session_state['authenticated'] = True
                st.rerun()  # 密码正确，刷新页面以加载主系统
            else:
                st.error("❌ 密码错误，请重新输入！")

    # 停止后续所有代码的运行，直到密码正确
    st.stop()


# ==========================================
# 2. 辅助函数：模板生成与数据处理 (支持多资产)
# ==========================================
@st.cache_data
def generate_template(num_assets=20):
    """生成包含20种资产的标准数据导入模板"""
    dates = pd.date_range(start='2023-01-01', periods=250, freq='B')  # 生成约1年的工作日数据
    np.random.seed(42)

    # 构建基础市场因子，增加资产间的天然相关性
    market_factor = np.random.normal(0, 0.01, 250)

    data = {'Date': dates}
    for i in range(1, num_assets + 1):
        # 资产收益 = 市场因子带来的系统性风险 + 异质风险
        beta = np.random.uniform(0.5, 1.5)
        idiosyncratic_risk = np.random.normal(0, 0.015, 250)
        data[f'Asset_{i}_Returns'] = beta * market_factor + idiosyncratic_risk

    df = pd.DataFrame(data)
    return df


def convert_df(df, format_type):
    """将 DataFrame 转换为下载格式"""
    if format_type == "csv":
        return df.to_csv(index=False).encode('utf-8')
    elif format_type == "xlsx":
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
            df.to_excel(writer, index=False, sheet_name='Sheet1')
        return output.getvalue()


# ==========================================
# 3. 侧边栏：模型选择与数据导入
# ==========================================
with st.sidebar:
    st.header("⚙️ 控制面板")

    # 下载模板
    st.subheader("1. 数据模板下载 (20+资产)")
    template_df = generate_template(num_assets=20)
    col1, col2 = st.columns(2)
    with col1:
        st.download_button(label="下载 CSV 模板", data=convert_df(template_df, "csv"),
                           file_name="multi_asset_template.csv", mime="text/csv")
    with col2:
        st.download_button(label="下载 Excel 模板", data=convert_df(template_df, "xlsx"),
                           file_name="multi_asset_template.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    st.markdown("---")

    # 上传数据
    st.subheader("2. 导入分析数据")
    uploaded_file = st.file_uploader("支持 .csv, .xls, .xlsx", type=["csv", "xls", "xlsx"])

    st.markdown("---")

    # 模型选择
    st.subheader("3. 选择建模引擎")
    model_category = st.selectbox(
        "模型大类",
        ["线性相关性 (Linear)", "非参数相关性 (Non-parametric)", "Copula 函数", "多元极值理论 (Multivariate EVT)",
         "动态相关性 (Dynamic)"]
    )

    if model_category == "线性相关性 (Linear)":
        model_type = st.radio("具体模型", ["Pearson 相关系数", "协方差矩阵 (Covariance Matrix)"])
    elif model_category == "非参数相关性 (Non-parametric)":
        model_type = st.radio("具体模型", ["Spearman's Rho", "Kendall's Tau"])
    elif model_category == "Copula 函数":
        model_type = st.radio("具体模型", ["Gaussian Copula", "Student-t Copula", "Clayton Copula"])
    elif model_category == "多元极值理论 (Multivariate EVT)":
        model_type = "Multivariate EVT"
    else:
        model_type = st.radio("具体模型", ["EWMA (指数加权移动平均)", "DCC-GARCH"])

# ==========================================
# 4. 主程序逻辑：数据加载与模型计算
# ==========================================
if uploaded_file is not None:
    try:
        if uploaded_file.name.endswith('.csv'):
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file)

        if 'Date' in df.columns:
            df['Date'] = pd.to_datetime(df['Date'])
            df.set_index('Date', inplace=True)

        numeric_df = df.select_dtypes(include=[np.number])
        asset_columns = numeric_df.columns.tolist()

        st.success(f"数据导入成功！检测到 {len(asset_columns)} 种资产，{len(numeric_df)} 条数据。")

        with st.expander("预览输入数据 (Input Indicators) - 支持左右滑动查看多资产"):
            st.dataframe(numeric_df.head())

        st.markdown(f'<h3 class="section-header">🖥️ 模型计算结果：{model_type}</h3>', unsafe_allow_html=True)

        result_df = None
        fig = None

        # -----------------------------------
        # 模型 1 & 2：线性与非参数相关性 (支持完全 N*N 矩阵)
        # -----------------------------------
        if model_type in ["Pearson 相关系数", "协方差矩阵 (Covariance Matrix)", "Spearman's Rho", "Kendall's Tau"]:
            if model_type == "Pearson 相关系数":
                result_df = numeric_df.corr(method='pearson')
            elif model_type == "协方差矩阵 (Covariance Matrix)":
                result_df = numeric_df.cov()
            elif model_type == "Spearman's Rho":
                result_df = numeric_df.corr(method='spearman')
            elif model_type == "Kendall's Tau":
                result_df = numeric_df.corr(method='kendall')

            # 绘制全矩阵动态热力图，适应20+资产
            fig = px.imshow(
                result_df,
                text_auto=False,  # 多资产下关掉自动数字标注以防拥挤，可通过悬停查看
                aspect="auto",
                color_continuous_scale='RdBu_r',
                title=f"{model_type} 全局矩阵热力图 ({len(asset_columns)}x{len(asset_columns)})"
            )
            fig.update_layout(height=600)

        # -----------------------------------
        # 模型 3, 4, 5：局部/配对观测模型 (引入资产选择器)
        # -----------------------------------
        else:
            # 对于非全局矩阵展示的模型，提供配对选择器
            st.markdown("#### 🔍 深度分析：选择资产配对 (Pairwise Selection)")
            sel_col1, sel_col2 = st.columns(2)
            with sel_col1:
                col_x = st.selectbox("选择资产 X", asset_columns, index=0)
            with sel_col2:
                # 默认选择第二个资产，如果总资产数>=2
                default_y_idx = 1 if len(asset_columns) > 1 else 0
                col_y = st.selectbox("选择资产 Y", asset_columns, index=default_y_idx)

            # -----------------------------------
            # 模型 3：Copula 函数
            # -----------------------------------
            if model_category == "Copula 函数":
                st.info(f"计算全投资组合的经验累积分布，当前图表展示 **{col_x}** 与 **{col_y}** 的二元相依结构。")

                # N 维经验累积分布转化
                u_full = numeric_df.rank(pct=True)
                result_df = u_full  # 输出全矩阵的边缘概率

                # 绘制配对的 2D 散点图
                fig = px.scatter(
                    u_full, x=col_x, y=col_y,
                    title=f"{model_type} 经验 Copula 二元散点图 (Marginal Probabilities)",
                    labels={col_x: f"U({col_x})", col_y: f"V({col_y})"},
                    color_discrete_sequence=['#2a5298'],
                    opacity=0.7
                )

                if model_type == "Student-t Copula":
                    st.write("**模型特性：** 包含厚尾特征，能够捕捉资产间的联合极端变动。")
                elif model_type == "Clayton Copula":
                    st.write(
                        "**模型特性：** 具有不对称性，常用于捕捉资产在市场暴跌时的下尾部极度相关性 (Lower Tail Dependence)。")

            # -----------------------------------
            # 模型 4：多元极值理论 (Multivariate EVT)
            # -----------------------------------
            elif model_type == "Multivariate EVT":
                st.info(f"采用 POT (Peaks Over Threshold) 方法。图表展示 **{col_x}** 与 **{col_y}** 的尾部相依性。")
                threshold = st.slider("设置联合分位数阈值 (如 0.90 表示关注最极端的 10% 风险事件)", 0.80, 0.99, 0.90)

                # 全局筛选逻辑：在此处我们简化为导出特定两资产的极值，若要导出全矩阵的需更复杂的布尔掩码
                evt_mask = (numeric_df[col_x] > numeric_df[col_x].quantile(threshold)) & (
                            numeric_df[col_y] > numeric_df[col_y].quantile(threshold))
                evt_data = numeric_df[evt_mask]

                # 结果表格输出这两列的极值日
                result_df = numeric_df[[col_x, col_y]].copy()
                result_df['Is_Tail_Event'] = evt_mask

                fig = go.Figure()
                fig.add_trace(
                    go.Scatter(x=numeric_df[col_x], y=numeric_df[col_y], mode='markers', name='常规数据 (Normal)',
                               marker=dict(color='lightgrey', opacity=0.5)))
                fig.add_trace(
                    go.Scatter(x=evt_data[col_x], y=evt_data[col_y], mode='markers', name='联合尾部极值 (Joint EVT)',
                               marker=dict(color='red', size=8)))
                fig.update_layout(title=f"多元极值理论: {col_x} & {col_y} 联合尾部相依性", xaxis_title=col_x,
                                  yaxis_title=col_y)

            # -----------------------------------
            # 模型 5：动态相关性 (Dynamic)
            # -----------------------------------
            elif model_category == "动态相关性 (Dynamic)":
                st.info(f"计算选定配对 **{col_x}** 与 **{col_y}** 的时变相关性。")

                if model_type == "EWMA (指数加权移动平均)":
                    lambda_param = st.slider("衰减因子 Lambda (λ) [RiskMetrics 推荐值为 0.94]", 0.80, 0.99, 0.94)

                    var_x = numeric_df[col_x].ewm(alpha=1 - lambda_param).var()
                    var_y = numeric_df[col_y].ewm(alpha=1 - lambda_param).var()
                    cov_xy = numeric_df[[col_x, col_y]].ewm(alpha=1 - lambda_param).cov().unstack()[col_x][col_y]

                    ewma_corr = cov_xy / np.sqrt(var_x * var_y)
                    result_df = pd.DataFrame(
                        {'Date': numeric_df.index, f'EWMA_Corr({col_x},{col_y})': ewma_corr}).set_index('Date')

                    fig = px.line(result_df, y=f'EWMA_Corr({col_x},{col_y})',
                                  title=f"EWMA 动态相关性走势 (λ={lambda_param})", color_discrete_sequence=['#1e3c72'])

                elif model_type == "DCC-GARCH":
                    st.info("展示基于代理窗口的滚动动态轨迹。真实 DCC 模型需在服务器端使用 ARCH 引擎执行对数似然最大化。")
                    window = st.slider("计算窗口 (Rolling Window, 天)", 10, 100, 20)

                    dcc_proxy = numeric_df[col_x].rolling(window).corr(numeric_df[col_y])
                    result_df = pd.DataFrame(
                        {'Date': numeric_df.index, f'DCC_Proxy_Corr({col_x},{col_y})': dcc_proxy}).set_index('Date')

                    fig = px.line(result_df, y=f'DCC_Proxy_Corr({col_x},{col_y})',
                                  title=f"DCC-GARCH (代理) 动态相关性走势图", color_discrete_sequence=['#e74c3c'])

        # ==========================================
        # 5. 输出展示与导出
        # ==========================================
        if fig:
            st.plotly_chart(fig, use_container_width=True)

        st.subheader("📊 输出指标 (Output Parameters)")
        if result_df is not None:
            # 优化表格展示：多资产矩阵可能会非常宽，Streamlit 天然支持左右滑动
            st.dataframe(result_df.style.background_gradient(cmap='Blues'), use_container_width=True)

            st.markdown("**⬇️ 下载当前计算结果**")
            col1, col2, col3 = st.columns([1, 1, 2])
            with col1:
                st.download_button("导出 CSV", data=convert_df(result_df.reset_index(), "csv"),
                                   file_name=f"{model_type}_result.csv", mime="text/csv")
            with col2:
                st.download_button("导出 Excel", data=convert_df(result_df.reset_index(), "xlsx"),
                                   file_name=f"{model_type}_result.xlsx",
                                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    except Exception as e:
        st.error(f"处理数据时出错，请检查数据格式是否与模板一致。错误信息: {e}")

else:
    st.info("👈 请在左侧面板下载数据模板，并在填写后上传以启动量化模型。")