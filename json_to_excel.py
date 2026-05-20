import json
import pandas as pd
import os

def convert_jira_json_to_excel(json_file_path: str, excel_file_path: str):
    """
    Đọc dữ liệu Jira issues từ file JSON và chuyển đổi sang file Excel.
    """
    if not os.path.exists(json_file_path):
        print(f"Lỗi: File JSON không tồn tại tại đường dẫn '{json_file_path}'")
        return

    try:
        with open(json_file_path, 'r', encoding='utf-8') as f:
            jira_data = json.load(f)
    except json.JSONDecodeError:
        print(f"Lỗi: Không thể đọc file JSON '{json_file_path}'. Đảm bảo đây là JSON hợp lệ.")
        return
    except Exception as e:
        print(f"Lỗi khi đọc file JSON: {e}")
        return

    if not isinstance(jira_data, list):
        print("Lỗi: Dữ liệu JSON không phải là một danh sách các issue.")
        return

    processed_issues = []
    for issue in jira_data:
        fields = issue.get('fields', {})
        
        # Lấy các trường cơ bản
        key = issue.get('key', 'N/A')
        summary = fields.get('summary', 'N/A')
        description = fields.get('description', 'N/A')
        created = fields.get('created', 'N/A')
        
        # Lấy các trường lồng nhau
        status = fields.get('status', {}).get('name', 'N/A')
        priority = fields.get('priority', {}).get('name', 'N/A')
        issuetype = fields.get('issuetype', {}).get('name', 'N/A')
        
        # Lấy customfield_10000 (Markets)
        # Cần xử lý các trường customfield có thể là dict, list hoặc string
        markets_raw = fields.get('customfield_10000', 'N/A')
        markets = 'N/A'
        if isinstance(markets_raw, dict):
            markets = markets_raw.get('value', 'N/A')
        elif isinstance(markets_raw, list):
            markets = ", ".join([item.get('value', str(item)) if isinstance(item, dict) else str(item) for item in markets_raw])
        else:
            markets = str(markets_raw)

        processed_issues.append({
            'Key': key,
            'Summary': summary,
            'Description': description,
            'Status': status,
            'Priority': priority,
            'Issue Type': issuetype,
            'Markets': markets,
            'Created Date': created,
            # Thêm các trường khác nếu cần
        })

    if not processed_issues:
        print("Không có dữ liệu issue nào để chuyển đổi.")
        return

    df = pd.DataFrame(processed_issues)

    try:
        df.to_excel(excel_file_path, index=False)
        print(f"✅ Đã chuyển đổi thành công {len(processed_issues)} issue sang file Excel: '{excel_file_path}'")
    except Exception as e:
        print(f"Lỗi khi lưu file Excel: {e}")

if __name__ == "__main__":
    json_input_file = "jira_issues.json"  # Tên file JSON đầu ra từ get.py
    excel_output_file = "jira_issues.xlsx" # Tên file Excel mong muốn

    convert_jira_json_to_excel(json_input_file, excel_output_file)