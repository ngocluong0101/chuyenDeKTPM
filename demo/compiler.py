"""Plan Compiler: kiểm tra Plan bằng quy tắc cố định (không dùng LLM), theo mục 3.2 của báo cáo."""

OPS = {
    ">": lambda a, b: a > b,
    ">=": lambda a, b: a >= b,
    "<": lambda a, b: a < b,
    "<=": lambda a, b: a <= b,
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
}
ORDERING_OPS = {">", ">=", "<", "<="}
INCIDENT_KEYS = {"id", "title", "description"}


def successors(step):
    return [t for t in (step.get("next"), step.get("on_true"), step.get("on_false")) if t]


def _reach(by_id, start, banned=None):
    seen, stack = set(), [start]
    while stack:
        cur = stack.pop()
        if cur in seen or cur == banned:
            continue
        seen.add(cur)
        stack.extend(successors(by_id[cur]))
    return seen


def dominators(steps, start, sid):
    """Các bước nằm trên MỌI đường đi từ bước bắt đầu tới `sid` (chắc chắn đã chạy trước `sid`)."""
    by_id = {s["id"]: s for s in steps}
    return {r for r in by_id if r != sid and sid not in _reach(by_id, start, banned=r)}


def compile_plan(plan, tools, stage="full"):
    """Trả về danh sách lỗi: {step, kind, msg}. kind: 'fix' (Planner tự sửa được) | 'tool_missing' (phải báo kỹ sư sửa TSG)."""
    errs = []

    def err(step, msg, kind="fix"):
        errs.append({"step": step, "kind": kind, "msg": msg})

    steps = plan.get("steps") or []
    ids = [s.get("id") for s in steps]
    if not steps:
        err(None, "Plan không có bước nào")
        return errs
    if len(set(ids)) != len(ids):
        err(None, "Có id bước bị trùng")
    by_id = {s["id"]: s for s in steps if s.get("id")}
    start = plan.get("start")
    if start not in by_id:
        err(None, f"Bước bắt đầu '{start}' không tồn tại")
        return errs

    for s in steps:
        sid, typ = s.get("id"), s.get("type")
        if typ not in ("action", "condition", "event"):
            err(sid, f"Loại bước '{typ}' không hợp lệ")
            continue
        targets = successors(s)
        for t in targets:
            if t not in by_id:
                err(sid, f"Bước kế tiếp '{t}' không tồn tại")
        if typ in ("action", "event") and (s.get("on_true") or s.get("on_false")):
            err(sid, "Bước hành động/sự kiện chỉ được có một bước kế tiếp (next)")
        if typ == "condition" and not (s.get("on_true") and s.get("on_false")):
            err(sid, "Bước điều kiện phải có đủ on_true và on_false")
        if typ == "event":
            sec = s.get("seconds")
            if not isinstance(sec, (int, float)) or sec <= 0:
                err(sid, "Bước sự kiện hẹn giờ phải có seconds > 0")

    if errs:
        return errs

    # Mọi bước đều phải đến được từ bước bắt đầu
    seen, stack = set(), [start]
    while stack:
        cur = stack.pop()
        if cur in seen:
            continue
        seen.add(cur)
        stack.extend(successors(by_id[cur]))
    for sid in by_id:
        if sid not in seen:
            err(sid, "Bước không thể đến được từ bước bắt đầu: không có bước nào trỏ tới nó. Hãy nối nó vào luồng "
                     "(đặt nó làm next/on_true/on_false của một bước khác, đúng theo TSG) hoặc bỏ nếu thừa")

    # Mọi bước đều phải đi được tới một bước kết thúc (tránh vòng lặp không lối thoát)
    reverse = {sid: [] for sid in by_id}
    for sid, s in by_id.items():
        for t in successors(s):
            reverse[t].append(sid)
    terminals = [sid for sid, s in by_id.items() if not successors(s)]
    if not terminals:
        err(None, "Plan không có bước kết thúc")
    can_end, stack = set(), list(terminals)
    while stack:
        cur = stack.pop()
        if cur in can_end:
            continue
        can_end.add(cur)
        stack.extend(reverse[cur])
    for sid in by_id:
        if sid not in can_end:
            err(sid, "Không có đường đi tới bước kết thúc")

    if stage == "schema":
        return errs

    # Luồng dữ liệu: bước nguồn phải chắc chắn đã chạy trước bước dùng nó (nằm trên mọi đường đi)
    dom_cache = {}

    def ancestors(sid):
        if sid not in dom_cache:
            dom_cache[sid] = dominators(steps, start, sid)
        return dom_cache[sid]

    def check_source(sid, src, label):
        if not isinstance(src, dict) or src.get("from") not in ("incident", "step", "const"):
            err(sid, f"{label}: nguồn dữ liệu không hợp lệ")
            return None
        if src["from"] == "incident":
            if src.get("key") not in INCIDENT_KEYS:
                err(sid, f"{label}: thông tin sự cố '{src.get('key')}' không tồn tại (chỉ có {sorted(INCIDENT_KEYS)})")
            return "string"
        if src["from"] == "const":
            if "value" not in src:
                err(sid, f"{label}: thiếu giá trị hằng")
                return None
            v = src["value"]
            if v is None or v == "":
                err(sid, f"{label}: giá trị hằng đang để trống. Nếu tham số này phải lấy từ kết quả của một bước trước "
                         "(ví dụ danh sách phiên cần đóng lấy từ bước liệt kê phiên), thì khung Plan đang thiếu bước đó "
                         "hoặc đặt nó sai chỗ: bước lấy dữ liệu phải nằm trên MỌI đường đi dẫn tới bước này")
                return None
            return "number" if isinstance(v, (int, float)) and not isinstance(v, bool) else "string"
        ref = by_id.get(src.get("step"))
        if ref is None or ref.get("type") != "action":
            err(sid, f"{label}: bước nguồn '{src.get('step')}' không tồn tại hoặc không phải bước HÀNH ĐỘNG. "
                     "Dữ liệu phải lấy từ một bước hành động đứng trước (bước lấy dữ liệu), không lấy từ bước điều kiện/sự kiện "
                     "hay từ chính bước này; nếu chưa có bước nào lấy dữ liệu đó thì khung Plan đang thiếu bước ấy")
            return None
        if src["step"] not in ancestors(sid):
            err(sid, f"{label}: bước '{src['step']}' không chắc chắn đã chạy trước bước này")
            return None
        spec = tools.get(ref.get("tool"))
        if spec is None:
            return None
        out_type = spec["outputs"].get(src.get("output"))
        if out_type is None:
            err(sid, f"{label}: bước '{src['step']}' ({ref.get('tool')}) không có đầu ra '{src.get('output')}' "
                     f"(có: {sorted(spec['outputs'])})")
        return out_type

    for s in steps:
        sid, typ = s["id"], s["type"]
        if typ == "action":
            tool = s.get("tool")
            if not tool or tool == "NONE":
                desc = s.get("missing_tool_description") or "không rõ"
                err(sid, f"Bước này cần một công cụ chưa có trong danh mục: {desc}", kind="tool_missing")
                continue
            spec = tools.get(tool)
            if spec is None:
                err(sid, f"Công cụ '{tool}' không có trong danh mục")
                continue
            inputs = s.get("inputs") or {}
            for p in spec["inputs"]:
                if p not in inputs:
                    err(sid, f"Thiếu tham số bắt buộc '{p}' của công cụ {tool}")
            for p in inputs:
                if p not in spec["inputs"]:
                    err(sid, f"Công cụ {tool} không có tham số '{p}' (có: {sorted(spec['inputs'])})")
            for p, src in inputs.items():
                if p in spec["inputs"]:
                    got = check_source(sid, src, f"tham số '{p}'")
                    must_from = spec.get("input_sources", {}).get(p)
                    if must_from and isinstance(src, dict) and src.get("from") != must_from:
                        err(sid, f"tham số '{p}' phải lấy từ thông tin sự cố (from=incident), không phải giá trị khác")
                    want = spec.get("input_types", {}).get(p, "string")
                    if got is not None and got != want:
                        err(sid, f"tham số '{p}' cần kiểu {want} nhưng nguồn đưa vào là {got}"
                                 + (" (với giá trị hằng, hãy ghi đúng số)" if want == "number" and src.get("from") == "const" else ""))
        elif typ == "condition":
            lt = check_source(sid, s.get("left"), "vế trái")
            rt = check_source(sid, s.get("right"), "vế phải")
            op = s.get("op")
            if op not in OPS:
                err(sid, f"Toán tử '{op}' không hợp lệ (dùng: {sorted(OPS)})")
            elif op in ORDERING_OPS and (lt not in (None, "number") or rt not in (None, "number")):
                err(sid, "So sánh thứ tự (>, <, >=, <=) chỉ áp dụng cho số")
    return errs
