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

# Custom CSS đẹp giống file HTML
st.markdown("""
<style>
    .main-header { font-size: 28px; font-weight: 700; color: #1F4E79; margin-bottom: 8px; }
    .sub-header { font-size: 16px; color: #555; margin-bottom: 20px; }
    .stButton>button { width: 100%; height: 55px; font-size: 18px; font-weight: 700; background: #1F4E79; }
    .metric-card {
        background: white; padding: 16px; border-radius: 10px; 
        text-align: center; box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        border: 1px solid #e2e8f0;
    }
    .metric-num { font-size: 28px; font-weight: 800; margin: 0; }
    .metric-label { font-size: 13px; color: #64748b; margin-top: 4px; }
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

                # Preview columns
                col1, col2 = st.columns(2)
                with col1:
                    st.write("**Cột trong Master:**")
                    st.write(master_df.columns.tolist())
                with col2:
                    st.write("**Cột trong New:**")
                    st.write(new_df.columns.tolist())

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

                    st.subheader("📊 Kết quả phân tích")

                    cols = st.columns(5)
                    cols[0].metric("Master", len(master_df))
                    cols[1].metric("New List", len(new_df))
                    cols[2].metric("Duplicate ≥70%", dup, delta_color="inverse")
                    cols[3].metric("Similar 50-69%", sim)
                    cols[4].metric("Không match", no_match)

                    # Hiển thị bảng
                    st.dataframe(result_df, use_container_width=True, height=500)

                    # Download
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