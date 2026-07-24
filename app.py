import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.subplots as sp
import plotly.graph_objects as go

# ตั้งค่าหน้าเว็บ Streamlit
st.set_page_config(
    page_title="Global Smart Money & Sector Flow Analyzer",
    page_icon="📈",
    layout="wide"
)

st.title("🌐 Global Sector & Asian Markets Total Dollar Volume Web App")
st.markdown("เรดาร์วิเคราะห์กระแสเงินสดจริง (Total Dollar Volume) สำหรับสายเล่นรอบเกาะติดนวัตกรรม สิทธิบัตรโลก และงบการเงินหุ้นต่างประเทศ")

# ==========================================
# เพิ่มปุ่มซ่อน/แสดง Sidebar ตามที่มึงต้องการ
# ==========================================
hide_sidebar_style = """
    <style>
    [data-testid="stSidebar"] {
        display: block;
    }
    </style>
"""
# ถ้าอยากให้ซ่อนแถบเมนูอัตโนมัติหรือสลับโหมด สามารถใช้ปุ่มควบคุมได้เลย
st.sidebar.header("⚙️ ตั้งค่าเรดาร์ลงทุน")

# ปุ่มกดซ่อน/แสดง Sidebar แบบเสริมความสะดวก
show_settings = st.sidebar.checkbox("แสดงแผงตั้งค่าเรดาร์", value=True)
if not show_settings:
    st.markdown(
        """
        <style>
            [data-testid="stSidebar"] {display: none;}
        </style>
        """,
        unsafe_allow_html=True
    )

time_period = st.sidebar.selectbox("เลือกช่วงเวลาวิเคราะห์กราฟ", ["6mo", "1y", "2y"], index=1)
ma_window = st.sidebar.slider("ค่าเฉลี่ยเคลื่อนที่ (Moving Average Window)", min_value=3, max_value=20, value=7)

# ดึงข้อมูลแบบอัตโนมัติทันที
with st.spinner("กำลังดึงข้อมูลสดจากตลาดหุ้นโลก เอเชีย และไทย... รอแป๊บนะเพื่อน!"):
    
    assets = {
        'Tech (XLK)': 'XLK',
        'Healthcare (XLV)': 'XLV',
        'Energy (XLE)': 'XLE',
        'Financials (XLF)': 'XLF',
        'Comm Services (XLC)': 'XLC',
        'China (FXI)': 'FXI',
        'Japan (EWJ)': 'EWJ',
        'Korea (EWY)': 'EWY',
        'Gold (GLD)': 'GLD'
    }

    data_dollar_vol = pd.DataFrame()

    # 1. ดึงข้อมูลหุ้นต่างประเทศหลัก
    for name, ticker in assets.items():
        try:
            df = yf.download(ticker, period=time_period, interval="1d", progress=False)
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.droplevel(1)
            if 'Close' in df.columns and 'Volume' in df.columns:
                calc_vol = df['Close'] * df['Volume']
                if not calc_vol.empty and calc_vol.sum() > 0:
                    data_dollar_vol[name] = calc_vol
        except Exception as e:
            print(f"ข้าม {name}: {e}")

    # 2. ดึงข้อมูล SET50
    try:
        df_set = yf.download('^SET50.BK', period=time_period, interval="1d", progress=False)
        if isinstance(df_set.columns, pd.MultiIndex):
            df_set.columns = df_set.columns.droplevel(1)
        if 'Close' in df_set.columns and 'Volume' in df_set.columns:
            set_vol = df_set['Close'] * df_set['Volume']
            if not set_vol.empty:
                data_dollar_vol['SET50 (TH)'] = set_vol
    except Exception as e:
        print(f"ข้าม SET50: {e}")

    # ตรวจสอบความสมบูรณ์ของข้อมูลก่อนคำนวณ
    if not data_dollar_vol.empty:
        data_dollar_vol = data_dollar_vol.ffill().dropna(how='all')
        
        macro_cols = [c for c in data_dollar_vol.columns if c != 'SET50 (TH)']
        if macro_cols:
            data_dollar_vol['Total Market Volume'] = data_dollar_vol[macro_cols].sum(axis=1)
            
        vol_smooth = data_dollar_vol.rolling(window=ma_window, min_periods=1).mean()

        # สร้าง Subplots 2 ช่อง
        fig = sp.make_subplots(
            rows=2, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.1,
            row_heights=[0.35, 0.65],
            subplot_titles=(
                "Macro & Safe Haven Liquidity (Total Market Volume & Gold)", 
                "Global Sectors, Asian Markets & SET50 Volume (Sorted Hover & Distinct Colors)"
            )
        )

        # ชุดสีนีออนเด่นชัด
        colors = {
            'Tech (XLK)': 'rgb(0, 255, 255)',         # ฟ้าสว่าง
            'Healthcare (XLV)': 'rgb(0, 255, 128)',   # เขียวมิ้นท์
            'Energy (XLE)': 'rgb(255, 128, 0)',       # ส้มเข้ม
            'Financials (XLF)': 'rgb(192, 128, 255)', # ม่วงอ่อน
            'Comm Services (XLC)': 'rgb(255, 0, 128)',# ชมพูบานเย็นสด
            'China (FXI)': 'rgb(255, 50, 50)',       # แดงสด
            'Japan (EWJ)': 'rgb(255, 255, 0)',       # เหลืองนีออน
            'Korea (EWY)': 'rgb(128, 128, 255)',     # น้ำเงินรอยัล
            'SET50 (TH)': 'rgb(220, 220, 220)',     # เทาเงินสว่างเด่นชัด
            'Gold (GLD)': 'rgb(255, 215, 0)',         # ทองคำ
            'Total Market Volume': 'rgb(255, 255, 255)' # ขาว
        }

        for name in vol_smooth.columns:
            if name in ['Total Market Volume', 'Gold (GLD)']:
                r = 1
                line_width = 3.5
            else:
                r = 2
                line_width = 2.5

            fig.add_trace(
                go.Scatter(
                    x=vol_smooth.index,
                    y=vol_smooth[name],
                    mode='lines',
                    name=name,
                    line=dict(width=line_width, color=colors.get(name, 'rgb(200,200,200)')),
                    hovertemplate=(
                        f"<b>{name}</b><br>"
                        "Date: %{x}<br>"
                        "Volume Value: %{y:,.0f}<br>"
                        "<extra></extra>"
                    )
                ),
                row=r, col=1
            )

        fig.update_layout(
            template="plotly_dark",
            hovermode="x unified",
            legend=dict(x=1.02, y=0.95, bgcolor="rgba(0,0,0,0.5)", font=dict(size=10)),
            margin=dict(l=50, r=180, t=80, b=50),
            height=750,
            hoverlabel=dict(namelength=-1)
        )

        fig.update_yaxes(title_text="Macro USD Vol", row=1, col=1)
        fig.update_yaxes(title_text="Sector/Asian/TH Vol", row=2, col=1)

        # แสดงผลกราฟ
        st.plotly_chart(fig, use_container_width=True)
        st.success("อัปเดตระบบพร้อมปุ่มซ่อนแถบตั้งค่าเรียบร้อยเพื่อน ลุยส่องเรดาร์กันเลย!")
    else:
        st.error("⚠️ ไม่สามารถดึงข้อมูลได้ในขณะนี้ ลองตรวจสอบการเชื่อมต่ออินเทอร์เน็ตแล้วรีเฟรชหน้าเว็บใหม่อีกครั้งเพื่อน!")
