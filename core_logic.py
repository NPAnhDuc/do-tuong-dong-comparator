import google.generativeai as genai
import json
import os
from typing import List, Dict

class SimilarityEngine:
    def __init__(self, api_key: str):
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-2.5-flash', generation_config={"temperature": 0})

    def _parse_json(self, text: str):
        try:
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text:
                text = text.split("```")[1].strip()
            return json.loads(text)
        except Exception:
            return None

    def compare(self, master_list: List[Dict], new_list: List[Dict], threshold: int = 50):
        """
        Logic cốt lõi để so sánh hai danh sách test case.
        """
        # Giới hạn dữ liệu để tránh quá giới hạn token (Token Limit)
        s1_json = json.dumps(master_list, ensure_ascii=False)[:20000]
        s2_json = json.dumps(new_list, ensure_ascii=False)[:20000]

        prompt = f"""Bạn là chuyên gia phân tích kế hoạch kiểm thử phần mềm.
So sánh từng kế hoạch trong NEW LIST với MASTER LIST.
Chỉ dựa trên 3 trường: Description (50%), Summary (30%), Markets (20%).

MASTER LIST:
{s1_json}

NEW LIST:
{s2_json}

Trả về **chỉ JSON thuần**, không markdown:
[
  {{"new_id": index, "master_id": index, "similarity_score": 0-100, 
    "similarity_level": "DUPLICATE" hoặc "SIMILAR",
    "matched_fields": ["Description", ...], "reason": "lý do ngắn gọn"}}
]
Chỉ trả về các cặp có similarity_score >= {threshold}"""

        try:
            response = self.model.generate_content(prompt)
            matches = self._parse_json(response.text.strip())
            
            if not matches: return []
            
            # Lọc lại theo threshold
            return [
                m for m in matches 
                if isinstance(m.get('similarity_score'), (int, float)) 
                and m['similarity_score'] >= threshold
            ]
        except Exception as e:
            raise Exception(f"Lỗi xử lý AI: {str(e)}")