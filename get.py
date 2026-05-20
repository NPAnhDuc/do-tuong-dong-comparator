import requests
import urllib3
import json
import pandas as pd

# Tắt cảnh báo InsecureRequestWarning cho sạch terminal
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

JIRA_URL = "https://tms-uat.vinfast.vn"
PASSWORD = "ODA1NzE1NTg1OTQyOt632tYm0w2VgoWXtcdX0QkANSBb"

headers = {
    "Authorization": f"Bearer {PASSWORD}",
    "Accept": "application/json",
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def flatten_field(field_value):
    """Hàm hỗ trợ bóc tách dữ liệu từ các object phức tạp của Jira"""
    if field_value is None:
        return ""
    if isinstance(field_value, dict):
        # Ưu tiên lấy 'name', 'value' hoặc 'displayName' (cho Assignee)
        return field_value.get("name") or field_value.get("value") or field_value.get("displayName") or str(field_value)
    if isinstance(field_value, list):
        return ", ".join([flatten_field(i) for i in field_value if i is not None])
    return str(field_value)

try:
    print("=== ĐANG LẤY DỮ LIỆU TỪ JIRA ===")
    # Ví dụ: Lọc project SACO và chỉ lấy những issue đã Done
    jql = 'project = SACO AND status = "Done" ORDER BY updated DESC'
    
    search_params = {
        "jql": jql, 
        "maxResults": 100,
        "fields": "*navigable" # Lấy tất cả các cột hiển thị được trên Jira
    }

    search_res = requests.get(f"{JIRA_URL}/rest/api/2/search", headers=headers, params=search_params, verify=False, timeout=30)

    if search_res.status_code == 200:
        issues = search_res.json().get("issues", [])
        if issues:
            processed_data = []
            for iss in issues:
                # Khởi tạo dòng dữ liệu với cột Key
                row = {"Key": iss.get("key")}
                f = iss.get("fields", {})
                
                # Tự động duyệt qua TẤT CẢ các cột mà Jira trả về
                for field_name, field_value in f.items():
                    row[field_name] = flatten_field(field_value)
                
                processed_data.append(row)
            
            # Xuất trực tiếp ra Excel
            df = pd.DataFrame(processed_data)
            output_file = "jira_export_saco.xlsx"
            df.to_excel(output_file, index=False)
            print(f"✅ THÀNH CÔNG! Đã xuất {len(issues)} issues ra file: {output_file}")
        else:
            print("⚠️ Không tìm thấy dữ liệu.")
    else:
        print(f"❌ Lỗi API: {search_res.status_code} - {search_res.text}")

except Exception as e:
    print(f"❌ Có lỗi xảy ra: {e}")