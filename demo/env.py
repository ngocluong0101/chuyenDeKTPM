"""Môi trường giả lập cho kịch bản nghẽn Database Connection Pool (không kết nối hệ thống thật)."""

INCIDENT = {
    "id": "INC-1042",
    "title": "payment-service phản hồi chậm, nhiều yêu cầu bị timeout",
    "description": (
        "Cảnh báo tự động: dịch vụ thanh toán (payment-service) phản hồi chậm, nhiều yêu cầu báo lỗi "
        "timeout. Cơ sở dữ liệu liên quan: db-payment-01. Số kết nối của pool gần chạm mức tối đa."
    ),
}

APPROVED_POOL_LIMIT = 150

# expect / expect_tools: kết quả và chuỗi công cụ mà TSG yêu cầu cho kịch bản đó (dùng để chạy thử Plan trước khi duyệt)
SCENARIOS = {
    "idle": {"active": 97, "max": 100, "idle_sessions": 42, "expect": "closed",
             "expect_tools": ["identify_service", "get_pool_metrics", "list_idle_sessions", "terminate_sessions",
                              "get_pool_metrics", "close_incident"],
             "mo_ta": "Pool 97% do 42 phiên 'idle in transaction' bị treo -> đóng phiên là xong"},
    "no_idle": {"active": 97, "max": 100, "idle_sessions": 0, "expect": "closed",
                "expect_tools": ["identify_service", "get_pool_metrics", "list_idle_sessions", "increase_pool_size",
                                 "get_pool_metrics", "close_incident"],
                "mo_ta": "Pool 97% nhưng không có phiên treo -> tăng kích thước pool tạm thời"},
    "unresolved": {"active": 97, "max": 100, "idle_sessions": 5, "expect": "escalated",
                   "expect_tools": ["identify_service", "get_pool_metrics", "list_idle_sessions", "terminate_sessions",
                                    "get_pool_metrics", "escalate_incident"],
                   "mo_ta": "Chỉ có 5 phiên treo, pool vẫn cao sau khi xử lý -> leo thang cho DBA"},
    "healthy": {"active": 40, "max": 100, "idle_sessions": 0, "expect": "escalated",
                "expect_tools": ["identify_service", "get_pool_metrics", "escalate_incident"],
                "extra_latency": 1700, "extra_error": 8.0,
                "mo_ta": "Pool chỉ 40% (độ trễ cao do nguyên nhân khác) -> không phải nghẽn pool, chuyển kỹ sư"},
}


class ToolError(Exception):
    pass


class SimEnv:
    DB_ID = "db-payment-01"
    APP_USER = "payment_app"

    def __init__(self, scenario="idle"):
        cfg = SCENARIOS[scenario]
        self.active = cfg["active"]
        self.max = cfg["max"]
        self.sessions = [
            {"pid": 4000 + i, "user": self.APP_USER, "state": "idle in transaction", "idle_seconds": 600 + i * 20}
            for i in range(cfg["idle_sessions"])
        ]
        self.clock = 0
        self.audit = []
        self.extra_latency = cfg.get("extra_latency", 0)
        self.extra_error = cfg.get("extra_error", 0.0)

    def snapshot(self):
        """Chỉ số giả lập tại thời điểm hiện tại (độ trễ và lỗi tăng vọt khi pool gần đầy)."""
        u = self.active / self.max
        latency = 120 + 40 * u + 3000 * max(0.0, (u - 0.7) / 0.3) ** 2 + self.extra_latency
        error = 0.2 + 35 * max(0.0, (u - 0.85) / 0.15) ** 2 + self.extra_error
        return {"t": self.clock, "active": self.active, "max": self.max, "usage_pct": round(100 * u, 1),
                "latency_ms": int(round(latency)), "error_pct": round(error, 1), "idle_sessions": len(self.sessions)}

    def _check_db(self, db_id):
        if db_id != self.DB_ID:
            raise ToolError(f"Không tìm thấy cơ sở dữ liệu '{db_id}'")

    def _log(self, text):
        self.audit.append(f"[t+{self.clock}s] {text}")

    def pool_metrics(self, db_id):
        self._check_db(db_id)
        return {
            "active_connections": self.active,
            "max_connections": self.max,
            "usage_pct": round(100 * self.active / self.max, 1),
        }

    def idle_sessions(self, db_id, min_idle_seconds):
        self._check_db(db_id)
        ids = [s["pid"] for s in self.sessions if s["idle_seconds"] >= min_idle_seconds]
        return {"idle_session_ids": ids, "idle_count": len(ids)}

    def terminate_sessions(self, db_id, session_ids):
        self._check_db(db_id)
        done = 0
        for s in list(self.sessions):
            if s["pid"] in session_ids and s["user"] == self.APP_USER and s["state"] == "idle in transaction":
                self.sessions.remove(s)
                self.active -= 1
                done += 1
        self._log(f"Đóng {done} phiên idle-in-transaction của '{self.APP_USER}' trên {db_id}")
        return {"terminated_count": done}

    def set_pool_size(self, db_id, new_size):
        self._check_db(db_id)
        new_size = int(new_size)
        if new_size > APPROVED_POOL_LIMIT:
            raise ToolError(f"Kích thước pool {new_size} vượt mức tối đa được duyệt ({APPROVED_POOL_LIMIT})")
        self.max = max(self.max, new_size)
        self._log(f"Tăng kích thước pool của {db_id} lên {self.max}")
        return {"new_max_connections": self.max}

    def wait(self, seconds):
        self.clock += int(seconds)

    def close_incident(self, incident_id, note):
        self._log(f"Đóng sự cố {incident_id}: {note}")
        return {"status": "closed"}

    def escalate_incident(self, incident_id, team, note):
        self._log(f"Leo thang sự cố {incident_id} cho đội {team}: {note}")
        return {"status": "escalated"}
