import streamlit as st
import pandas as pd
import google.generativeai as genai
import json
import os
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# ====================== CONFIG ======================
st.set_page_config(
    page_title="So Sánh Độ Tương Đồng - VF6",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ====================== CUSTOM CSS ======================
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700&display=swap');

    :root {
        --primary: #0369a1;
        --bg-main: #f8fafc;
    }

    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
    .main { background-color: var(--bg-main); }
    
    .main-header { 
        font-size: 32px; font-weight: 800; color: #0f172a; 
        margin-bottom: 4px; letter-spacing: -1px;
    }
    .sub-header { font-size: 16px; color: #64748b; margin-bottom: 32px; }
    
    .stButton>button { 
        border-radius: 8px; font-weight: 600; transition: all 0.2s;
        background: var(--primary); border: none;
    }
    .stButton>button:hover { box-shadow: 0 4px 12px rgba(3, 105, 161, 0.2); transform: translateY(-1px); }

    .metric-card {
        background: white; padding: 20px; border-radius: 12px; 
        text-align: center; border: 1px solid #e2e8f0;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
        transition: transform 0.2s;
    }
    .metric-card:hover {
        transform: translateY(-2px); box-shadow: 0 10px 15px -3px rgba(0,0,0,0.1);
    }
    .metric-num { font-size: 26px; font-weight: 700; color: #0f172a; margin: 0; }
    .metric-label { font-size: 12px; color: #64748b; font-weight: 600; text-transform: uppercase; margin-bottom: 2px;}
    
    /* Style cho DataFrame */
    [data-testid="stDataFrame"] {
        background-color: white; padding: 10px; border-radius: 10px;
        border: 1px solid #e2e8f0;
    }
    
    /* Status Badge */
    .status-badge {
        padding: 4px 12px; border-radius: 20px; font-size: 12px; font-weight: 600;
    }

    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background-color: #0f172a;
    }
    [data-testid="stSidebar"] .stMarkdown p, [data-testid="stSidebar"] h2 {
        color: #f1f5f9 !important;
    }
    
</style>
""", unsafe_allow_html=True)

st.markdown('<h1 class="main-header">🔍 So Sánh Độ Tương Đồng — Kế Hoạch Kiểm Thử</h1>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">Sử dụng Gemini AI • Hỗ trợ Excel & CSV • Tự động tạo báo cáo</p>', unsafe_allow_html=True)

# ====================== GEMINI SETUP ======================
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel('gemini-2.5-flash', generation_config={"temperature": 0})

# ====================== SIDEBAR ======================
st.sidebar.header("📤 Upload Files")

master_file = st.sidebar.file_uploader("**1. MASTER LIST** (Kế hoạch cũ)", 
                                      type=["xlsx", "xls", "csv"], help="File Master")

new_file = st.sidebar.file_uploader("**2. NEW LIST** (Kế hoạch mới)", 
                                    type=["xlsx", "xls", "csv"], help="File cần so sánh")

threshold = st.sidebar.slider("Ngưỡng tương đồng (%)", min_value=40, max_value=90, value=50, step=5)

# ====================== MAIN ======================
if st.sidebar.button("🚀 Chạy Phân Tích", type="primary"):
    if not master_file or not new_file:
        st.error("❌ Vui lòng upload đủ 2 file!")
    else:
        with st.spinner("Đang đọc file và phân tích bằng Gemini..."):
            try:
                # Đọc file
                def read_file(file):
                    if file.name.endswith('.csv'):
                        return pd.read_csv(file)
                    return pd.read_excel(file)

                master_df = read_file(master_file)
                new_df = read_file(new_file)

                st.success(f"✅ Đọc file thành công! Master: **{len(master_df)}** | New: **{len(new_df)}** dòng")

                # Preview columns in expander to save space
                with st.expander("📋 Xem cấu trúc cột dữ liệu"):
                    c1, c2 = st.columns(2)
                    with c1:
                        st.info(f"**Master Columns:**\n\n {', '.join(master_df.columns.tolist())}")
                    with c2:
                        st.info(f"**New Columns:**\n\n {', '.join(new_df.columns.tolist())}")


                # Compact data
                s1 = master_df[['Description', 'Summary', 'Markets']].fillna('').to_dict(orient='records')
                s2 = new_df[['Description', 'Summary', 'Markets']].fillna('').to_dict(orient='records')

                # Prompt
                prompt = f"""Bạn là chuyên gia phân tích kế hoạch kiểm thử phần mềm.
So sánh từng kế hoạch trong NEW LIST với MASTER LIST.
Chỉ dựa trên 3 trường: Description (50%), Summary (30%), Markets (20%).

MASTER LIST ({len(s1)} items):
{json.dumps(s1, ensure_ascii=False)[:20000]}

NEW LIST ({len(s2)} items):
{json.dumps(s2, ensure_ascii=False)[:20000]}

Trả về **chỉ JSON thuần**, không markdown:
[
  {{"new_id": index, "master_id": index, "similarity_score": 0-100, 
    "similarity_level": "DUPLICATE" hoặc "SIMILAR",
    "matched_fields": ["Description", ...], "reason": "lý do ngắn gọn"}}
]
Chỉ trả về các cặp >= {threshold}%"""

                response = model.generate_content(prompt)
                text = response.text.strip()

                # Parse JSON
                if "```json" in text:
                    text = text.split("```json")[1].split("```")[0].strip()
                elif "```" in text:
                    text = text.split("```")[1].strip()

                matches = json.loads(text) if text else []

                # Filter
                matches = [m for m in matches if isinstance(m.get('similarity_score'), (int,float)) and m['similarity_score'] >= threshold]

                if not matches:
                    st.info("Không tìm thấy cặp tương đồng nào.")
                else:
                    # Tạo DataFrame chi tiết
                    detail_rows = []
                    for m in matches:
                        ni = int(m.get('new_id', -1))
                        mi = int(m.get('master_id', -1))
                        if ni < 0 or mi < 0: continue
                        
                        s2r = new_df.iloc[ni] if ni < len(new_df) else {}
                        s1r = master_df.iloc[mi] if mi < len(master_df) else {}
                        
                        detail_rows.append({
                            "NEW_Row": ni+1,
                            "NEW_Key": str(s2r.get('Key', ''))[:50],
                            "NEW_Summary": str(s2r.get('Summary', ''))[:300],
                            "NEW_Description": str(s2r.get('Description', ''))[:300],
                            "NEW_Markets": str(s2r.get('Markets', ''))[:150],
                            "MASTER_Row": mi+1,
                            "MASTER_Key": str(s1r.get('Key', ''))[:50],
                            "MASTER_Summary": str(s1r.get('Summary', ''))[:300],
                            "MASTER_Description": str(s1r.get('Description', ''))[:300],
                            "MASTER_Markets": str(s1r.get('Markets', ''))[:150],
                            "Similarity_Score": int(m.get('similarity_score', 0)),
                            "Similarity_Level": m.get('similarity_level', 'SIMILAR'),
                            "Matched_Fields": ', '.join(m.get('matched_fields', [])) if isinstance(m.get('matched_fields'), list) else str(m.get('matched_fields','')),
                            "Reason": str(m.get('reason', ''))[:200]
                        })

                    result_df = pd.DataFrame(detail_rows)

                    # Hiển thị Stats
                    dup = len([r for r in detail_rows if r['Similarity_Score'] >= 70])
                    sim = len(detail_rows) - dup
                    no_match = len(new_df) - len(set(r['NEW_Row']-1 for r in detail_rows))

                    st.markdown("### 📊 Kết quả phân tích")
                    
                    # Layout Cards
                    cols = st.columns(5)
                    def render_card(label, value, color="#0369a1"):
                        st.markdown(f"""
                        <div class="metric-card" style="border-left-color: {color}">
                            <div class="metric-label">{label}</div>
                            <div class="metric-num" style="color: {color if value != 0 else '#0f172a'}">{value}</div>
                        </div>
                        """, unsafe_allow_html=True)

                    with cols[0]: render_card("Master List", len(master_df))
                    with cols[1]: render_card("New List", len(new_df))
                    with cols[2]: render_card("Trùng lặp", dup, "#dc2626")
                    with cols[3]: render_card("Tương đồng", sim, "#d97706")
                    with cols[4]: render_card("Duy nhất", no_match, "#059669")

                    # Thêm Tabs để phân tách Dashboard và Data
                    tab1, tab2 = st.tabs(["📈 Tổng quan biểu đồ", "📄 Bảng dữ liệu chi tiết"])
                    
                    with tab1:
                        c1, c2 = st.columns([1, 2])
                        with c1:
                            # Biểu đồ tròn
                            chart_data = pd.DataFrame({
                                'Category': ['Trùng lặp', 'Tương đồng', 'Duy nhất'],
                                'Count': [dup, sim, no_match]
                            })
                            st.vega_lite_chart(chart_data, {
                                'mark': {'type': 'arc', 'innerRadius': 50},
                                'encoding': {
                                    'theta': {'field': 'Count', 'type': 'quantitative'},
                                    'color': {
                                        'field': 'Category', 'type': 'nominal',
                                        'scale': {'range': ['#dc2626', '#d97706', '#059669']}
                                    }
                                }
                            }, use_container_width=True)
                        with c2:
                            st.info(f"**💡 Nhận xét nhanh:**\n\n- Có **{dup}** mục trùng khớp hoàn toàn cần kiểm tra lại.\n- **{no_match}** nội dung mới hoàn toàn so với Master.\n- Ngưỡng lọc hiện tại: **{threshold}%**.")

                    with tab2:
                        # Hiển thị bảng với màu sắc cho score
                        st.dataframe(
                            result_df, 
                            use_container_width=True, 
                            height=500,
                            column_config={
                                "Similarity_Score": st.column_config.ProgressColumn(
                                    "Độ tương đồng (%)", format="%d%%", min_value=0, max_value=100
                                ),
                                "Jira_Link": st.column_config.LinkColumn("Link Jira")
                            }
                        )
                        
                        # Download button
                        csv = result_df.to_csv(index=False).encode('utf-8')
                        st.download_button(
                            label="📥 Tải kết quả CSV",
                            data=csv,
                            file_name=f"ket_qua_so_sanh_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                            mime="text/csv"
                        )

            except Exception as e:
                st.error(f"❌ Lỗi: {str(e)}")
                st.code(str(e))

else:
    st.info("👈 Vui lòng upload 2 file ở sidebar và nhấn **Chạy Phân Tích**")

st.caption("Powered by Gemini 2.5 Flash + Streamlit")