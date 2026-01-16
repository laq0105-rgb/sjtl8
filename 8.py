import streamlit as st
import math

# 设置页面配置：专业感、宽屏布局
st.set_page_config(page_title="矿热炉补偿演算系统", layout="centered")

# 自定义 CSS 提升 UI 整洁度
st.markdown("""
    <style>
    .main { background-color: #f8f9fa; }
    .stMetric { background-color: #ffffff; padding: 15px; border-radius: 10px; box-shadow: 0 2px 4px rgba(0,0,0,0.05); }
    </style>
    """, unsafe_allow_html=True)

st.title("⚡ 矿热炉低压无功补偿演算系统")
st.caption("依据锦州世纪通力技术标准（内蒙百特/新蒙新材料方案） [cite: 14, 18]")
st.divider()

# --- 第一步：核心数据输入 (居中放置) ---
with st.container():
    st.subheader("一、 输入已知参数")
    
    # 使用三列布局居中显示核心输入项
    in_col1, in_col2 = st.columns(2)
    
    with in_col1:
        calc_mode = st.radio("数据源模式", ["按有功功率反推", "直接输入有效容量"], horizontal=True)
        if calc_mode == "按有功功率反推":
            p_active = st.number_input("有功功率 P (kW)", value=48000, step=100)
            cos_phi1 = st.slider("自然功率因数 cosφ1", 0.40, 0.85, 0.55, 0.01)
            cos_phi2 = st.slider("目标功率因数 cosφ2", 0.85, 0.98, 0.85, 0.01)
            q_eff = p_active * (math.tan(math.acos(cos_phi1)) - math.tan(math.acos(cos_phi2))) # 
        else:
            q_eff = st.number_input("已知总有效补偿容量 (kVar)", value=43139.0)
            
    with in_col2:
        u_sys_common = st.number_input("系统常用电压 Us (V)", value=310)
        u_cap_rated = st.number_input("电容器额定电压 Un (V)", value=400)
        reactor_rate_pct = st.selectbox("串联电抗率 (%)", [1, 6, 12], index=0)
        reactor_rate = reactor_rate_pct / 100

# --- 第二步：演算逻辑计算 ---
# 协议核心公式：Q安装 = Q有效 * (1 - 电抗率) * (Un^2 / Us^2) 
q_install_calc = q_eff * (1 - reactor_rate) * (u_cap_rated**2 / u_sys_common**2)
u_terminal = u_sys_common / (1 - reactor_rate) # 参考端电压 

# --- 第三步：核心结论展示 (简约卡片风格) ---
st.divider()
st.subheader("二、 演算结论")

m_col1, m_col2, m_col3 = st.columns(3)
m_col1.metric("演算安装总容量", f"{q_install_calc:.0f} kVar")
m_col2.metric("每相演算容量", f"{q_install_calc/3:.0f} kVar")
m_col3.metric("端电压 (参考)", f"{u_terminal:.1f} V")

# --- 第四步：硬件选型与物理配置 ---
st.divider()
st.subheader("三、 物理配置清单 (分相反推)")

hw_col1, hw_col2 = st.columns([1, 1.2])

with hw_col1:
    st.write("🔧 **硬件选型设置**")
    q_single_unit = st.number_input("单台电容器容量 (kVar)", value=90.0)
    units_per_step = st.number_input("单支路电容器数量 (台)", value=6)
    contactor_rated = st.number_input("真空接触器额定电流 (A)", value=1800)
    steps_per_cabinet = st.slider("每柜设计路数", 4, 10, 6)

# 物理配置反推计算 
q_step = q_single_unit * units_per_step # 单路(支路)容量 
total_steps_phase = math.ceil((q_install_calc / 3) / q_step) # 总路数 
num_cabinets_phase = math.ceil(total_steps_phase / steps_per_cabinet) # 总柜数 
actual_q_total = q_step * total_steps_phase * 3 # 实配总安装容量

with hw_col2:
    st.write("📦 **配置清单建议**")
    st.info(f"""
    * **建议柜数**: {num_cabinets_phase} 台/相 (三相共 {num_cabinets_phase*3} 台柜) 
    * **投切路数**: {total_steps_phase} 路/相
    * **单路容量**: {q_step:.0f} kVar ({units_per_step}台 × {q_single_unit}kVar) 
    * **实配总安装容量**: {actual_q_total:.0f} kVar (凑整后) 
    """)

# --- 第五步：安全性校核 ---
st.divider()
# I = Q / (1.732 * U) 
i_step_run = q_step / (math.sqrt(3) * u_sys_common / 1000)
load_ratio = (i_step_run / contactor_rated) * 100

if load_ratio < 70:
    st.success(f"✅ **电气校核通过**: 单路运行电流 {i_step_run:.2f}A，接触器负载率 {load_ratio:.1f}%，处于安全裕量区间。 ")
else:
    st.warning(f"⚠️ **负载率警告**: 当前负载率 {load_ratio:.1f}% 已接近或超过 70% 建议值。 ")

st.caption("注：计算公式已严格执行技术协议 4.3 节之工程放大标准。 ")
