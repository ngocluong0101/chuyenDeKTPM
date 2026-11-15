"""Danh mục công cụ đã đăng ký (Planner chỉ được chọn từ đây) và cách chạy từng công cụ."""
import re

import llm
from env import ToolError

# kind: script (chạy xác định) | semantic (có dùng LLM) ; risk: read | low | medium | high
TOOLS = {
    "identify_service": {
        "kind": "semantic", "risk": "read",
        "description": "Đọc mô tả sự cố và trích ra tên dịch vụ bị ảnh hưởng cùng mã cơ sở dữ liệu (db_id) liên quan.",
        "inputs": {"incident_text": "Nội dung mô tả sự cố"},
        "input_sources": {"incident_text": "incident"},
        "outputs": {"service": "string", "db_id": "string"},
    },
    "get_pool_metrics": {
        "kind": "script", "risk": "read",
        "description": "Lấy số kết nối đang dùng, kích thước tối đa và phần trăm sử dụng của connection pool.",
        "inputs": {"db_id": "Mã cơ sở dữ liệu"},
        "outputs": {"active_connections": "number", "max_connections": "number", "usage_pct": "number"},
    },
    "list_idle_sessions": {
        "kind": "script", "risk": "read",
        "description": "Liệt kê các phiên ở trạng thái 'idle in transaction' đã treo quá số giây cho trước.",
        "inputs": {"db_id": "Mã cơ sở dữ liệu", "min_idle_seconds": "Số giây treo tối thiểu"},
        "input_types": {"min_idle_seconds": "number"},
        "outputs": {"idle_session_ids": "list", "idle_count": "number"},
    },
    "terminate_sessions": {
        "kind": "script", "risk": "high",
        "description": "Đóng các phiên 'idle in transaction' của tài khoản ứng dụng theo danh sách mã phiên. Hành động có tác động lớn.",
        "inputs": {"db_id": "Mã cơ sở dữ liệu", "session_ids": "Danh sách mã phiên cần đóng"},
        "input_types": {"session_ids": "list"},
        "outputs": {"terminated_count": "number"},
    },
    "increase_pool_size": {
        "kind": "script", "risk": "medium",
        "description": "Tăng tạm thời kích thước tối đa của connection pool (không vượt mức đã được duyệt).",
        "inputs": {"db_id": "Mã cơ sở dữ liệu", "new_size": "Kích thước pool mới"},
        "input_types": {"new_size": "number"},
        "outputs": {"new_max_connections": "number"},
    },
    "close_incident": {
        "kind": "script", "risk": "low",
        "description": "Đóng sự cố kèm ghi chú tóm tắt các hành động đã làm.",
        "inputs": {"incident_id": "Mã sự cố", "note": "Ghi chú tóm tắt"},
        "input_sources": {"incident_id": "incident", "note": "const"},
        "outputs": {"status": "string"},
    },
    "escalate_incident": {
        "kind": "script", "risk": "low",
        "description": "Chuyển (leo thang) sự cố cho một đội kỹ sư kèm ghi chú những gì đã làm.",
        "inputs": {"incident_id": "Mã sự cố", "team": "Tên đội nhận", "note": "Ghi chú"},
        "input_sources": {"incident_id": "incident", "team": "const", "note": "const"},
        "outputs": {"status": "string"},
    },
    # Công cụ gây nhiễu: có trong danh mục nhưng kịch bản này không cần
    "get_cpu_usage": {
        "kind": "script", "risk": "read",
        "description": "Lấy mức sử dụng CPU của một máy chủ.",
        "inputs": {"host": "Tên máy chủ"},
        "outputs": {"cpu_pct": "number"},
    },
    "restart_service": {
        "kind": "script", "risk": "high",
        "description": "Khởi động lại một dịch vụ ứng dụng. Hành động có tác động lớn.",
        "inputs": {"service": "Tên dịch vụ"},
        "outputs": {"status": "string"},
    },
}


class Context:
    def __init__(self, env, incident, use_llm=True):
        self.env = env
        self.incident = incident
        self.use_llm = use_llm
        self.llm_calls = 0


def _identify_service(text, ctx):
    rule = {
        "service": (re.search(r"\(([a-z0-9-]+)\)", text) or [None, "unknown"])[1],
        "db_id": (re.search(r"\bdb-[a-z0-9-]+", text) or [None, ""])[0],
    }
    if ctx.use_llm and llm.available():
        schema = {"type": "object", "properties": {"service": {"type": "string"}, "db_id": {"type": "string"}},
                  "required": ["service", "db_id"]}
        out = llm.chat_json(
            "Trích tên dịch vụ và mã cơ sở dữ liệu (dạng db-...) từ mô tả sự cố. Chỉ dùng thông tin có trong văn bản.",
            text, schema)
        ctx.llm_calls += 1
        if out.get("db_id") and out["db_id"] in text:  # kiểm tra đầu ra LLM có thật trong văn bản
            return out
    return rule


def run_tool(name, args, ctx):
    env = ctx.env
    if name == "identify_service":
        return _identify_service(args["incident_text"], ctx)
    if name == "get_pool_metrics":
        return env.pool_metrics(args["db_id"])
    if name == "list_idle_sessions":
        return env.idle_sessions(args["db_id"], int(args["min_idle_seconds"]))
    if name == "terminate_sessions":
        return env.terminate_sessions(args["db_id"], list(args["session_ids"]))
    if name == "increase_pool_size":
        return env.set_pool_size(args["db_id"], args["new_size"])
    if name == "close_incident":
        return env.close_incident(args["incident_id"], args["note"])
    if name == "escalate_incident":
        return env.escalate_incident(args["incident_id"], args["team"], args["note"])
    raise ToolError(f"Công cụ '{name}' chưa được cài đặt trong môi trường demo")
