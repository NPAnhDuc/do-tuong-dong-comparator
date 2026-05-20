from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict
import os
from dotenv import load_dotenv
from core_logic import SimilarityEngine

load_dotenv()

# ====================== CONFIG ======================
app = FastAPI(
    title="AI Similarity Comparison API",
    description="API so sánh độ tương đồng kế hoạch kiểm thử sử dụng Gemini AI",
    version="1.0.0"
)

# Thêm CORS để ứng dụng Web (Frontend) có thể gọi API này
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Trong sản xuất nên thay "*" bằng domain của web
    allow_methods=["*"],
    allow_headers=["*"],
)

# Khởi tạo Engine logic
engine = SimilarityEngine(api_key=os.getenv("GEMINI_API_KEY"))

# ====================== MODELS ======================
class TestCase(BaseModel):
    Description: str
    Summary: str
    Markets: str
    Key: Optional[str] = ""

class CompareRequest(BaseModel):
    master_list: List[TestCase]
    new_list: List[TestCase]
    threshold: int = 50

class ComparisonResult(BaseModel):
    new_id: int
    master_id: int
    similarity_score: float
    similarity_level: str
    matched_fields: List[str]
    reason: str

# ====================== ENDPOINTS ======================
@app.post("/analyze-similarity", response_model=List[ComparisonResult])
async def analyze_similarity(request: CompareRequest):
    if not request.master_list or not request.new_list:
        raise HTTPException(status_code=400, detail="Danh sách không được để trống")

    s1 = [item.dict() for item in request.master_list]
    s2 = [item.dict() for item in request.new_list]

    try:
        results = engine.compare(s1, s2, request.threshold)
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi khi gọi AI: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)