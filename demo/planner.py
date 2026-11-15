"""Planner: TSG -> Plan, theo chuỗi của LLexus: chọn công cụ -> dựng khung Plan -> điền chi tiết từng bước,
sau đó Plan Compiler kiểm tra; lỗi sửa được thì chạy lại bước lỗi kèm lý do, lỗi thiếu công cụ thì phản hồi cho kỹ sư sửa TSG."""
import json
import os
import sys

import llm
from compiler import OPS, compile_plan, dominators, successors
from tools import TOOLS

MAX_ROUNDS = 3
SYSTEM = ("You are the Planner of an incident-management system. You convert a troubleshooting guide (TSG) "
          "into a precise, executable plan. Follow the TSG faithfully: do not invent steps, tools or numbers. "
          "Write step descriptions in Vietnamese, short.")

EXAMPLE = {
    "steps": [
        {"id": "s1", "type": "action", "description": "Lấy độ trễ của web server", "next": "s2", "on_true": None, "on_false": None, "seconds": None},
        {"id": "s2", "type": "condition", "description": "Độ trễ vượt ngưỡng?", "next": None, "on_true": "s3", "on_false": "s5", "seconds": None},
        {"id": "s3", "type": "action", "description": "Tăng số máy chủ", "next": "s4", "on_true": None, "on_false": None, "seconds": None},
        {"id": "s4", "type": "event", "description": "Chờ 1 giờ rồi kiểm tra lại", "next": "s1", "on_true": None, "on_false": None, "seconds": 3600},
        {"id": "s5", "type": "action", "description": "Đóng sự cố", "next": None, "on_true": None, "on_false": None, "seconds": None},
    ]
}

SCHEMA_STAGE = {
    "type": "object",
    "properties": {"steps": {"type": "array", "items": {"type": "object", "properties": {
        "id": {"type": "string"},
        "type": {"type": "string", "enum": ["action", "condition", "event"]},
        "description": {"type": "string"},
        "next": {"type": ["string", "null"]},
        "on_true": {"type": ["string", "null"]},
        "on_false": {"type": ["string", "null"]},
        "seconds": {"type": ["integer", "null"]},
    }, "required": ["id", "type", "description", "next", "on_true", "on_false", "seconds"]}}},
    "required": ["steps"],
}


OUT = {"fn": lambda m: print(m, flush=True)}


def say(msg=""):
    OUT["fn"](msg)


def catalog(names):
    lines = []
    for n in names:
        t = TOOLS[n]
        ins = ", ".join(
            f"{p} ({d}; kiểu {t.get('input_types', {}).get(p, 'string')}"
            + {"incident": "; luôn lấy từ thông tin sự cố", "const": "; luôn là giá trị hằng viết theo TSG"}.get(
                t.get("input_sources", {}).get(p), "") + ")"
            for p, d in t["inputs"].items())
        outs = ", ".join(f"{o}:{ty}" for o, ty in t["outputs"].items())
        lines.append(f"- {n} [{t['kind']}, rủi ro {t['risk']}]: {t['description']}\n    inputs: {ins}\n    outputs: {outs}")
    return "\n".join(lines)


# ---------- Giai đoạn 1: chọn công cụ ----------
def select_tools(tsg):
    schema = {"type": "object", "properties": {"tools": {"type": "array", "items": {"type": "string", "enum": list(TOOLS)}}},
              "required": ["tools"]}
    user = (f"TSG:\n{tsg}\n\nAvailable tools:\n{catalog(TOOLS)}\n\n"
            "Select every tool that may be needed to carry out this TSG (be generous, but skip tools the TSG never needs). "
            "Return the tool names.")
    out = llm.chat_json(SYSTEM, user, schema)
    return [t for t in out["tools"] if t in TOOLS]


# ---------- Giai đoạn 2: khung Plan ----------
ORPHAN_MSG = "không thể đến được"


def _schema_errors(steps):
    return compile_plan({"start": steps[0]["id"] if steps else None, "steps": steps}, TOOLS, stage="schema")


def _reachable(steps):
    by_id = {s["id"]: s for s in steps}
    seen, stack = set(), [steps[0]["id"]]
    while stack:
        cur = stack.pop()
        if cur in seen or cur not in by_id:
            continue
        seen.add(cur)
        stack.extend(successors(by_id[cur]))
    return seen


def repair_orphans(tsg, steps):
    """Nối lại các bước 'mồ côi' (không bước nào trỏ tới): hỏi LLM một câu hẹp 'con trỏ nào theo TSG nên dẫn tới bước này',
    chỉ được chọn trong các con trỏ đang có trên các bước đã đến được."""
    by_id = {s["id"]: s for s in steps}
    for _ in range(4):
        errs = _schema_errors(steps)
        orphans = [e["step"] for e in errs if e["step"] and ORPHAN_MSG in e["msg"]]
        if not orphans or len(orphans) != len(errs):
            break
        orphan = by_id[orphans[0]]
        reach = _reachable(steps)
        slots = [f"{s['id']}.{f}" for s in steps if s["id"] in reach for f in ("next", "on_true", "on_false") if s.get(f)]
        listing = "\n".join(
            f"- {s['id']} [{s['type']}] {s['description']} | next={s.get('next')} on_true={s.get('on_true')} on_false={s.get('on_false')}"
            for s in steps)
        user = (f"TSG:\n{tsg}\n\nPlan skeleton:\n{listing}\n\n"
                f"Step {orphan['id']} (\"{orphan['description']}\") is not reached by any step. Choose the ONE pointer "
                "(step.field) that, according to the TSG, should lead to it. That pointer's current target will be replaced, "
                "so prefer a pointer whose current target does not match what the TSG says should happen next.")
        out = llm.chat_json(SYSTEM, user, {"type": "object", "properties": {"slot": {"enum": slots}}, "required": ["slot"]})
        sid, field = out["slot"].split(".")
        say(f"    nối lại bước mồ côi: {sid}.{field} -> {orphan['id']}")
        by_id[sid][field] = orphan["id"]
    return steps

def plan_schema(tsg, tools, extra_feedback=""):
    feedback, last = "", None
    for attempt in range(1, MAX_ROUNDS + 1):
        user = (f"TSG:\n{tsg}\n\nSelected tools: {', '.join(tools)}\n\n"
                "Produce the plan skeleton as a flowchart.\n"
                "Rules:\n"
                "- Steps are numbered s1, s2, ...; the first step is where execution starts.\n"
                "- type 'action': does one operation with a tool. 'next' is the following step id, or null if execution ends here.\n"
                "- type 'condition': a yes/no decision written as a question. Set 'on_true' and 'on_false' to step ids; 'next' is null.\n"
                "- type 'event': a timed wait. Set 'seconds' (> 0) and 'next'.\n"
                "- Fields that do not apply are null. Every TSG decision becomes a condition step.\n"
                "- Every path must finish at an action step whose 'next' is null (e.g. closing or escalating the incident). "
                "If the TSG finishes in different ways, create a separate ending step for each.\n"
                "- Do not add steps the TSG does not describe.\n"
                "- A condition step only DECIDES. Any data it needs must come from a separate action step placed BEFORE it "
                "(e.g. 'Lấy mức dùng pool' then 'Mức dùng pool vượt 90%?'). If the TSG says to get/measure something again "
                "('lấy lại'), create another action step for it.\n"
                "- Every verb in the TSG that fetches, lists, closes, escalates, increases or terminates something is its own action step.\n"
                "- When the TSG says 'if A, do X; otherwise do Y', the condition's on_true goes to X and on_false goes to Y.\n\n"
                f"Example of the format (different TSG):\n{json.dumps(EXAMPLE, ensure_ascii=False)}\n")
        if extra_feedback:
            user += ("\nA previous skeleton was rejected later, when its details were filled in, because:\n"
                     f"{extra_feedback}\nBuild a corrected skeleton (most likely a data-fetching action step is missing).\n")
        if feedback:
            user += f"\nYour previous answer was rejected by the Plan Compiler:\n{feedback}\nPrevious answer:\n{json.dumps(last, ensure_ascii=False)}\nFix these problems.\n"
        out = llm.chat_json(SYSTEM, user, SCHEMA_STAGE, temperature=0.0 if attempt == 1 else 0.4, seed=7 + attempt)
        steps = out["steps"]
        for s in steps:
            for k in ("next", "on_true", "on_false"):
                if s.get(k) in ("", "null", "None"):
                    s[k] = None
            if s["type"] != "event":
                s["seconds"] = None
            else:
                s.setdefault("seconds", None)
        errs = _schema_errors(steps)
        say(f"    khung Plan lần {attempt}: {len(steps)} bước, {len(errs)} lỗi")
        if errs and all(ORPHAN_MSG in e["msg"] for e in errs):
            steps = repair_orphans(tsg, steps)
            errs = _schema_errors(steps)
            say(f"    sau khi tự nối lại: {len(errs)} lỗi")
        if not errs:
            return steps
        feedback = "\n".join(f"- [{e['step'] or 'Plan'}] {e['msg']}" for e in errs)
        last = steps
    raise RuntimeError("Không dựng được khung Plan hợp lệ sau nhiều lần thử:\n" + feedback)


# ---------- Giai đoạn 3: chi tiết từng bước ----------
def bfs_order(steps):
    by_id = {s["id"]: s for s in steps}
    order, seen, queue = [], set(), [steps[0]["id"]]
    while queue:
        cur = queue.pop(0)
        if cur in seen:
            continue
        seen.add(cur)
        order.append(cur)
        queue.extend(successors(by_id[cur]))
    return order


def data_menu(steps, sid, done):
    """Liệt kê chính xác dữ liệu bước `sid` được phép dùng: thông tin sự cố + đầu ra của các bước hành động đứng trước đã có công cụ."""
    anc = dominators(steps, steps[0]["id"], sid)
    lines = ["Data you may use:", "- from 'incident': key id | title | description"]
    refs = []
    for s in steps:
        if s["id"] in anc and s["id"] in done and done[s["id"]].get("tool") in TOOLS:
            spec = TOOLS[done[s["id"]]["tool"]]
            refs.extend((f"{s['id']}.{o}", ty) for o, ty in spec["outputs"].items())
            outs = ", ".join(f"{s['id']}.{o} (type {ty})" for o, ty in spec["outputs"].items())
            lines.append(f"- step {s['id']} (tool {done[s['id']]['tool']}): {outs}")
    return "\n".join(lines), refs


def context_text(steps, done):
    lines = ["Steps of the plan:"]
    for s in steps:
        extra = f" (uses tool {done[s['id']]['tool']})" if s["id"] in done and done[s["id"]].get("tool") else ""
        lines.append(f"- {s['id']} [{s['type']}] {s['description']}{extra}")
    return "\n".join(lines)


def detail_action(tsg, tools, steps, step, done, feedback):
    names = list(tools)
    menu, refs = data_menu(steps, step["id"], done)
    base = (f"TSG:\n{tsg}\n\n{context_text(steps, done)}\n\n"
            f"Current step: {step['id']} — {step['description']}\n\n")
    fb = f"\nYour previous answer for this step was rejected:\n{feedback}\nFix these problems.\n" if feedback else ""

    # Pha 1: chọn công cụ (hoặc báo thiếu công cụ)
    schema1 = {"type": "object", "properties": {
        "tool": {"type": "string", "enum": names + ["NONE"]},
        "missing_tool_description": {"type": ["string", "null"]},
    }, "required": ["tool", "missing_tool_description"]}
    out1 = llm.chat_json(SYSTEM, base + f"Available tools:\n{catalog(names)}\n\n"
                         "Choose exactly ONE tool that performs what the current step says. If no available tool can do it, "
                         "set tool to NONE and describe in Vietnamese the missing tool in missing_tool_description. "
                         "Do NOT force a wrong tool.\n" + fb, schema1)
    tool = out1["tool"]
    if tool == "NONE":
        return {"tool": "NONE", "inputs": {}, "missing_tool_description": out1.get("missing_tool_description")}

    # Pha 2: gán từng tham số của công cụ; nguồn cho phép được giới hạn theo kiểu tham số do công cụ quy định
    spec = TOOLS[tool]
    props = {}
    for p in spec["inputs"]:
        want = spec.get("input_types", {}).get(p, "string")
        forced = spec.get("input_sources", {}).get(p)
        typed = [r for r, t in refs if t == want]
        if forced:
            froms = [forced]
        else:
            froms = (["step"] if typed else []) + ["const"] + (["incident"] if want == "string" else [])
        value_type = {"number": ["number", "null"], "list": ["null"]}.get(want, ["string", "null"])
        props[p] = {"type": "object", "properties": {
            "from": {"enum": froms}, "step_output": {"enum": typed + [None]},
            "key": {"enum": ["id", "title", "description", None]}, "value": {"type": value_type},
        }, "required": ["from", "step_output", "key", "value"]}
    schema2 = {"type": "object", "properties": props, "required": list(props)}
    out2 = llm.chat_json(SYSTEM, base + f"Chosen tool:\n{catalog([tool])}\n\n{menu}\n\n"
                         "Bind EVERY input parameter of the chosen tool:\n"
                         "- from 'incident': set key to id, title or description.\n"
                         "- from 'step': set step_output to ONE reference listed under 'Data you may use' (e.g. s1.db_id).\n"
                         "- from 'const': set value to a literal taken from the TSG (a JSON number for number parameters, "
                         "e.g. 300 for 5 minutes or 150; otherwise a short Vietnamese string such as a team name or a note "
                         "describing what was done).\n- Unused fields are null.\n" + fb, schema2)
    inputs = {}
    for p, b in out2.items():
        if b["from"] == "incident":
            inputs[p] = {"from": "incident", "key": b["key"]}
        elif b["from"] == "step" and b.get("step_output"):
            st, outp = b["step_output"].split(".", 1)
            inputs[p] = {"from": "step", "step": st, "output": outp}
        else:
            inputs[p] = {"from": "const", "value": b["value"]}
    return {"tool": tool, "inputs": inputs, "missing_tool_description": None}


def detail_condition(tsg, tools, steps, step, done, feedback):
    menu, refs = data_menu(steps, step["id"], done)
    schema = {"type": "object", "properties": {
        "left": {"enum": [r for r, t in refs if t == "number"] or [""]},
        "op": {"type": "string", "enum": list(OPS)}, "right_value": {"type": "number"},
    }, "required": ["left", "op", "right_value"]}
    user = (f"TSG:\n{tsg}\n\n{context_text(steps, done)}\n\n"
            f"Current condition step: {step['id']} — {step['description']}\n\n{menu}\n\n"
            "Turn the question into a comparison: left is the reference (from 'Data you may use') of the measured value the "
            "question is about, op is the operator, right_value is the number from the TSG. The comparison must be TRUE when "
            "the answer to the question is yes (e.g. 'usage above 90%' -> usage_pct > 90).\n")
    if feedback:
        user += f"\nYour previous answer for this step was rejected:\n{feedback}\nFix these problems.\n"
    out = llm.chat_json(SYSTEM, user, schema)
    st, outp = (out["left"].split(".", 1) + [""])[:2]
    return {"left": {"from": "step", "step": st, "output": outp},
            "op": out["op"], "right": {"from": "const", "value": out["right_value"]}}


def reflect_actions(tsg, plan):
    """Tự kiểm tra các bước hành động: công cụ + tham số có thực sự làm đúng việc mà mô tả bước nêu không."""
    schema = {"type": "object", "properties": {"ok": {"type": "boolean"}, "problem": {"type": "string"}},
              "required": ["ok", "problem"]}
    errs = []
    for s in plan["steps"]:
        if s["type"] != "action" or s.get("tool") not in TOOLS:
            continue
        spec = TOOLS[s["tool"]]
        user = (f"TSG:\n{tsg}\n\nAn action step of the plan: \"{s['description']}\"\n"
                f"It runs the tool '{s['tool']}' whose purpose is: {spec['description']}\n\n"
                "Does this tool do exactly what the step says? If the step needs a capability the tool does not have "
                "(for example sending an email when the tool only closes incidents), answer ok=false and say what is missing. "
                "Answer ok=true only if the tool really performs the step.")
        out = llm.chat_json(SYSTEM, user, schema)
        if not out["ok"]:
            errs.append({"step": s["id"], "kind": "fix", "msg": "Tự kiểm tra (self-reflection) phát hiện công cụ không khớp bước: "
                         + out["problem"] + ". Nếu không có công cụ phù hợp, đặt tool=NONE và mô tả công cụ còn thiếu."})
    return errs


def reflect_conditions(tsg, plan):
    """Tự kiểm tra (self-reflection): LLM rà lại từng bước điều kiện so với TSG. Trả về danh sách lỗi sửa được."""
    by_id = {s["id"]: s for s in plan["steps"]}
    schema = {"type": "object", "properties": {"ok": {"type": "boolean"}, "problem": {"type": "string"}},
              "required": ["ok", "problem"]}

    def named(v):
        if v["from"] == "step":
            return f"{v['step']}({by_id[v['step']].get('tool')}).{v['output']}"
        return _src(v)

    errs = []
    for s in plan["steps"]:
        if s["type"] != "condition":
            continue
        test = f"{named(s['left'])} {s['op']} {named(s['right'])}"
        user = (f"TSG:\n{tsg}\n\nA condition step of the plan:\n- question: {s['description']}\n"
                f"- formal test: {test}\n"
                f"- if the test is TRUE the plan goes to: {by_id[s['on_true']]['description']}\n"
                f"- if the test is FALSE the plan goes to: {by_id[s['on_false']]['description']}\n\n"
                "Check against the TSG: (1) does the formal test (the measured value, operator and number) faithfully "
                "translate the question, so that TRUE means the answer is yes? (2) are the TRUE and FALSE destinations exactly "
                "what the TSG says to do when the answer is yes / no? Answer ok=true only if both hold; otherwise explain the "
                "problem in one short sentence.")
        out = llm.chat_json(SYSTEM, user, schema)
        if not out["ok"]:
            errs.append({"step": s["id"], "kind": "fix", "msg": "Tự kiểm tra (self-reflection) phát hiện: " + out["problem"]})
    return errs


def fill_details(tsg, tools, steps):
    by_id = {s["id"]: s for s in steps}
    order = bfs_order(steps)
    errors_by_step = {sid: "" for sid in order}
    feedback_for_tsg = []
    for rnd in range(1, MAX_ROUNDS + 1):
        todo = [sid for sid in order if errors_by_step[sid] != "ok"]
        say(f"    chi tiết bước, vòng {rnd}: xử lý {len(todo)} bước")
        done = {sid: by_id[sid] for sid in order if by_id[sid].get("tool") or by_id[sid].get("left")}
        for sid in todo:
            s = by_id[sid]
            fb = errors_by_step[sid] or ""
            if s["type"] == "action":
                s.update(detail_action(tsg, tools, steps, s, done, fb))
            elif s["type"] == "condition":
                s.update(detail_condition(tsg, tools, steps, s, done, fb))
            done[sid] = s
        plan = {"start": steps[0]["id"], "steps": steps}
        errs = compile_plan(plan, TOOLS)
        say(f"    Plan Compiler: {len(errs)} lỗi")
        if not [e for e in errs if e["kind"] == "fix"]:
            refl = reflect_actions(tsg, plan) + reflect_conditions(tsg, plan)
            say(f"    Tự kiểm tra bằng LLM (self-reflection): {len(refl)} vấn đề")
            errs = errs + refl
        feedback_for_tsg = [e for e in errs if e["kind"] == "tool_missing"]
        fixable = [e for e in errs if e["kind"] == "fix"]
        bad = {e["step"] for e in errs if e["step"]}
        for sid in order:
            msgs = [e["msg"] for e in fixable if e["step"] == sid]
            errors_by_step[sid] = "ok" if sid not in bad else "\n".join(f"- {m}" for m in msgs)
        for e in fixable:
            say(f"      - [{e['step'] or 'Plan'}] {e['msg']}")
        if not fixable:
            return plan, feedback_for_tsg, errs
    return {"start": steps[0]["id"], "steps": steps}, feedback_for_tsg, compile_plan({"start": steps[0]["id"], "steps": steps}, TOOLS)


def show_plan(plan):
    for s in plan["steps"]:
        if s["type"] == "action":
            risk = TOOLS[s["tool"]]["risk"] if s.get("tool") in TOOLS else "?"
            flag = "  <-- RỦI RO CAO, xem kỹ" if risk == "high" else ""
            binds = ", ".join(f"{p}={_src(v)}" for p, v in s["inputs"].items())
            say(f"  [{s['id']}] HÀNH ĐỘNG {s['description']}\n        công cụ {s.get('tool')}({binds}) -> {s.get('next') or 'KẾT THÚC'}{flag}")
        elif s["type"] == "condition":
            say(f"  [{s['id']}] ĐIỀU KIỆN  {s['description']}\n        {_src(s['left'])} {s['op']} {_src(s['right'])} ? đúng -> {s['on_true']}, sai -> {s['on_false']}")
        else:
            say(f"  [{s['id']}] SỰ KIỆN    {s['description']}\n        chờ {s['seconds']} giây -> {s['next']}")


def _src(v):
    if v["from"] == "const":
        return repr(v["value"])
    if v["from"] == "incident":
        return f"sự_cố.{v['key']}"
    return f"{v['step']}.{v['output']}"


def build_plan(tsg, label="TSG"):
    """Lõi của Planner (không đọc/ghi file, không hỏi người dùng); log qua say(). Trả về dict kết quả."""
    llm.calls["count"] = 0
    say(f"Planner — mô hình: {llm.MODEL} (Ollama, chạy cục bộ)\nTSG: {label}\n")
    say("[1/3] Chọn công cụ")
    tools = select_tools(tsg)
    say(f"    đã chọn: {', '.join(tools)}")
    extra, plan = "", None
    floor0 = llm.TEMP_FLOOR["value"]
    for attempt in (1, 2, 3):
        llm.SEED_OFFSET["value"] = 100 * (attempt - 1)
        llm.TEMP_FLOOR["value"] = max(floor0, 0.0 if attempt == 1 else 0.3)  # lần thử lại phải khác lần trước
        say(f"[2/3] Dựng khung Plan (lần thử {attempt}/3)" + (" — dựng lại vì lần trước chưa hợp lệ" if attempt > 1 else ""))
        try:
            steps = plan_schema(tsg, tools, extra)
        except RuntimeError:
            say("    không dựng được khung Plan hợp lệ, thử lại")
            continue
        say("[3/3] Điền chi tiết từng bước (công cụ, tham số, điều kiện)")
        plan, tsg_feedback, remaining = fill_details(tsg, tools, steps)
        fixable_left = [e for e in remaining if e["kind"] == "fix"]
        if not fixable_left:
            break
        extra = "\n".join(f"- [{e['step'] or 'Plan'}] {e['msg']}" for e in fixable_left)
    llm.TEMP_FLOOR["value"] = floor0
    if plan is None:
        say("\nPlanner không dựng được khung Plan hợp lệ sau 3 lần thử. Hãy viết lại TSG rõ ràng hơn "
            "(mỗi nhánh kết thúc nêu rõ) rồi chạy lại.")
        return {"plan": None, "tsg_feedback": [], "remaining": [], "llm_calls": llm.calls["count"]}
    plan["title"] = f"Plan sinh từ {label}"
    plan["approved"] = False
    say(f"\nSố lần gọi LLM của Planner: {llm.calls['count']}\n")
    return {"plan": plan, "tsg_feedback": tsg_feedback, "remaining": remaining, "llm_calls": llm.calls["count"]}


def generate(tsg_path, out_path, assume_yes=False):
    with open(tsg_path, encoding="utf-8") as f:
        tsg = f.read()
    res = build_plan(tsg, os.path.basename(tsg_path))
    plan, tsg_feedback, remaining = res["plan"], res["tsg_feedback"], res["remaining"]
    if plan is None:
        return 3

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    save = lambda: json.dump(plan, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    if tsg_feedback:
        save()
        say("PHẢN HỒI CHO NGƯỜI VIẾT TSG (Plan chưa thể thực thi được):")
        for e in tsg_feedback:
            say(f"  - [{e['step']}] {e['msg']}")
        say("\nHãy sửa TSG (dùng công cụ đã có hoặc bổ sung công cụ) rồi chạy lại Planner. Plan chưa được duyệt.")
        return 3
    if remaining:
        save()
        say("Plan Compiler vẫn còn lỗi, Plan chưa được duyệt:")
        for e in remaining:
            say(f"  - [{e['step'] or 'Plan'}] {e['msg']}")
        return 3

    say("Plan hợp lệ theo Plan Compiler. Kỹ sư xem lại Plan:\n")
    show_plan(plan)
    ok = assume_yes
    if not assume_yes:
        if sys.stdin.isatty():
            ok = input("\nDuyệt Plan này? [y/N] ").strip().lower() == "y"
        else:
            say("\n(Không có terminal tương tác; dùng --yes để tự duyệt.)")
    plan["approved"] = ok
    save()
    say(f"\nPlan đã {'ĐƯỢC DUYỆT' if ok else 'CHƯA được duyệt'} và lưu tại {out_path}")
    return 0 if ok else 1
