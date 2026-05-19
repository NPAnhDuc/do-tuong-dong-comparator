import streamlit as st
import pandas as pd
import google.generativeai as genai
import json
from dotenv import load_dotenv
import os

load_dotenv()

# ====================== CONFIG ======================
st.set_page_config(page_title="VF6 Test Plan Comparator", layout="wide")
st.title("🔍 VF6 Test Plan So Sánh Tương Đồng (Gemini)")

# Cấu hình Gemini
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel('gemini-2.5-flash', generation_config={"temperature": 0})

# ====================== INPUT ======================
st.sidebar.header("📥 Input")

master_url = st.sidebar.text_input(
    "Master Sheet URL (Ke Hoach Master)", 
    value="https://docs.google.com/spreadsheets/d/136WCUl8oCP3f9tl_CagY5OOpRNVadjPoz4azUxEk-7w/edit"
)

new_url = st.sidebar.text_input(
    "New Sheet URL (Ke Hoach Moi)", 
    value="https://docs.google.com/spreadsheets/d/1l8jy_qNdB1mjsToLJztTTwmfH1xmzTSf0M221FmAWzg/edit"
)

threshold = st.sidebar.slider("Ngưỡng tương đồng (%)", 50, 90, 50)

if st.sidebar.button("🚀 Bắt đầu So Sánh", type="primary"):
    with st.spinner("Đang đọc dữ liệu và so sánh bằng Gemini..."):
        try:
            # Đọc Google Sheet (public hoặc share với Anyone with link)
            master_df = pd.read_csv(master_url.replace('/edit', '/export?format=csv'))
            new_df = pd.read_csv(new_url.replace('/edit', '/export?format=csv'))

            st.success(f"Đọc xong: Master = {len(master_df)} rows | New = {len(new_df)} rows")

            # Chuẩn bị data cho Gemini (chỉ lấy 3 cột quan trọng)
            s1 = master_df[['Description', 'Summary', 'Markets']].fillna('').to_dict(orient='records')
            s2 = new_df[['Description', 'Summary', 'Markets']].fillna('').to_dict(orient='records')

            prompt = f"""Bạn là chuyên gia phân tích test plan.
So sánh từng kế hoạch trong NEW LIST với MASTER LIST.
Chỉ dùng 3 trường: Description (50%), Summary (30%), Markets (20%).

MASTER LIST ({len(s1)} items):
{json.dumps(s1, ensure_ascii=False)[:15000]}

NEW LIST ({len(s2)} items):
{json.dumps(s2, ensure_ascii=False)[:15000]}

Trả về **chỉ JSON** theo format sau, không có markdown:
[
  {{"new_id": index, "master_id": index, "similarity_score": 0-100, 
    "similarity_level": "DUPLICATE" hoặc "SIMILAR",
    "matched_fields": ["Description", ...],
    "reason": "lý do ngắn"}}
]
Chỉ trả về các cặp >= {threshold}%
"""

            response = model.generate_content(prompt)
            text = response.text.strip()

            # Parse JSON
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0]
            elif "```" in text:
                text = text.split("```")[1]

            matches = json.loads(text)

            if not matches:
                st.info("Không tìm thấy kế hoạch tương đồng nào.")
            else:
                # Hiển thị kết quả
                result_df = pd.DataFrame(matches)
                
                st.subheader(f"✅ Tìm thấy {len(result_df)} cặp tương đồng")
                st.dataframe(result_df, use_container_width=True, height=600)

                # Tải về CSV
                csv = result_df.to_csv(index=False).encode('utf-8')
                st.download_button("📥 Tải kết quả CSV", csv, "ket_qua_so_sanh.csv", "text/csv")

        except Exception as e:
            st.error(f"Lỗi: {e}")
            st.code(str(e))

else:
    st.info("Nhập URL 2 sheet rồi bấm **Bắt đầu So Sánh**")