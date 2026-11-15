"""Executor: chạy Plan đã duyệt một cách xác định, có kho trạng thái; không dùng LLM để quyết định luồng."""
from compiler import OPS, compile_plan
from env import ToolError
from tools import TOOLS, run_tool

MAX_STEPS = 200


class PlanRejected(Exception):
    pass


def _resolve(src, state, incident):
    if src["from"] == "incident":
        return incident[src["key"]]
    if src["from"] == "const":
        return src["value"]
    return state[src["step"]][src["output"]]


def execute(plan, ctx, log=print, on_step=None, gate=None):
    """Chạy Plan, trả về (trace, trạng thái cuối). Mỗi phần tử trace là một bước đã chạy.
    on_step(entry): gọi sau mỗi bước. gate(step, args) -> bool: nếu có, bước rủi ro cao chỉ chạy khi gate trả True."""
    if not plan.get("approved"):
        raise PlanRejected("Plan chưa được kỹ sư duyệt (approved=false) nên Executor từ chối chạy")
    errs = compile_plan(plan, TOOLS)
    if errs:
        raise PlanRejected("Plan không qua Plan Compiler: " + "; ".join(e["msg"] for e in errs))

    by_id = {s["id"]: s for s in plan["steps"]}
    state, trace = {}, []
    cur, status = plan["start"], "completed"

    while cur:
        if len(trace) >= MAX_STEPS:
            status = "aborted: vượt số bước tối đa"
            break
        step = by_id[cur]
        entry = {"id": cur, "type": step["type"], "description": step["description"], "t": ctx.env.clock}
        nxt = None
        try:
            if step["type"] == "action":
                args = {p: _resolve(src, state, ctx.incident) for p, src in step["inputs"].items()}
                if gate and TOOLS[step["tool"]]["risk"] == "high" and not gate(step, args):
                    entry.update(tool=step["tool"], kind=TOOLS[step["tool"]]["kind"], risk="high", inputs=args,
                                 outputs={}, skipped="kỹ sư từ chối", next=None)
                    trace.append(entry)
                    log(_format(entry, len(trace)))
                    if on_step:
                        on_step(entry)
                    status = "halted: kỹ sư từ chối bước rủi ro cao"
                    break
                out = run_tool(step["tool"], args, ctx)
                state[cur] = out
                entry.update(tool=step["tool"], kind=TOOLS[step["tool"]]["kind"], risk=TOOLS[step["tool"]]["risk"],
                             inputs=args, outputs=out)
                nxt = step.get("next")
            elif step["type"] == "condition":
                left = _resolve(step["left"], state, ctx.incident)
                right = _resolve(step["right"], state, ctx.incident)
                result = OPS[step["op"]](left, right)
                entry.update(expr=f"{left} {step['op']} {right}", result=result)
                nxt = step["on_true"] if result else step["on_false"]
            else:
                ctx.env.wait(step["seconds"])
                entry.update(waited=step["seconds"])
                nxt = step.get("next")
        except (ToolError, KeyError, TypeError, ValueError) as e:
            entry["error"] = f"{type(e).__name__}: {e}"
            trace.append(entry)
            log(_format(entry, len(trace)))
            if on_step:
                on_step(entry)
            status = "failed: dừng thực thi, cần kỹ sư xử lý"
            break
        entry["next"] = nxt
        trace.append(entry)
        log(_format(entry, len(trace)))
        if on_step:
            on_step(entry)
        cur = nxt
    return trace, status


def _format(e, n):
    head = f"  {n:>2}. [{e['id']}] {e['description']}"
    if "error" in e:
        return head + f"\n      LỖI: {e['error']}"
    if e["type"] == "action":
        flag = " (RỦI RO CAO)" if e.get("risk") == "high" else ""
        return head + f"\n      -> {e['tool']}{flag}  vào={e['inputs']}  ra={e['outputs']}"
    if e["type"] == "condition":
        return head + f"\n      -> {e['expr']} => {'ĐÚNG' if e['result'] else 'SAI'}"
    return head + f"\n      -> chờ {e['waited']} giây (đồng hồ giả lập)"
