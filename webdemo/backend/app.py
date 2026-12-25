"""Backend FastAPI cho web demo: dùng lại nguyên Planner/Executor/Compiler trong thư mục demo/."""
import json
import queue
import random
import sys
import threading
import time
import uuid
from pathlib import Path

from fastapi import Body, FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parents[2]
DEMO = ROOT / "demo"
sys.path.insert(0, str(DEMO))

import llm  # noqa: E402
import planner  # noqa: E402
from compiler import compile_plan  # noqa: E402
from env import INCIDENT, SCENARIOS, SimEnv  # noqa: E402
from executor import PlanRejected, execute  # noqa: E402
from tools import TOOLS, Context  # noqa: E402

DIST = ROOT / "webdemo" / "frontend" / "dist"
app = FastAPI(title="Demo Planner/Executor")

jobs = {}
job_lock = threading.Lock()


class RunBody(BaseModel):
    plan: dict
    scenario: str = "idle"
    use_llm: bool = True
    n: int = 10


def _scenario(name):
    if name not in SCENARIOS:
        raise HTTPException(400, f"Kịch bản không hợp lệ: {name}")
    return name


@app.get("/api/meta")
def meta():
    return {
        "model": llm.MODEL,
        "ollama": llm.available(),
        "incident": INCIDENT,
        "scenarios": [{"id": k, "desc": v["mo_ta"], "initial": SimEnv(k).snapshot()} for k, v in SCENARIOS.items()],
        "tools": {k: {"kind": v["kind"], "risk": v["risk"], "description": v["description"]} for k, v in TOOLS.items()},
    }


@app.get("/api/tsg")
def tsg_presets():
    notes = {"db_pool_v1": "v1 — có bước chưa có công cụ (xóa cache Redis)", "db_pool_v2": "v2 — đã sửa TSG"}
    return [{"name": p.stem, "title": notes.get(p.stem, p.stem), "text": p.read_text(encoding="utf-8")}
            for p in sorted((DEMO / "tsg").glob("*.md"))]


@app.get("/api/plan/saved")
def saved_plan():
    return json.loads((DEMO / "plans" / "saved_plan.json").read_text(encoding="utf-8"))


@app.post("/api/plan/generate")
def generate(body: dict = Body(...)):
    text = (body.get("tsg") or "").strip()
    if not text:
        raise HTTPException(400, "TSG đang trống")
    if not llm.available():
        raise HTTPException(503, f"Không thấy model '{llm.MODEL}' trong Ollama (chạy: ollama pull {llm.MODEL})")
    if not job_lock.acquire(blocking=False):
        raise HTTPException(409, "Planner đang chạy một yêu cầu khác")
    job_id = uuid.uuid4().hex[:8]
    q = queue.Queue()
    jobs[job_id] = q

    def work():
        planner.OUT["fn"] = lambda m: q.put({"type": "log", "text": m})
        llm.SEED_BASE["value"] = random.randint(0, 10**6)  # bấm lại thì kết quả khác, không lặp đúng lỗi cũ
        try:
            res = planner.build_plan(text, body.get("label") or "TSG nhập trên web")
            q.put({"type": "result", **res})
        except Exception as e:  # noqa: BLE001 - báo lỗi về giao diện thay vì làm sập luồng
            q.put({"type": "error", "text": f"{type(e).__name__}: {e}"})
        finally:
            planner.OUT["fn"] = lambda m: print(m, flush=True)
            llm.SEED_OFFSET["value"] = 0
            llm.SEED_BASE["value"] = 0
            job_lock.release()

    threading.Thread(target=work, daemon=True).start()
    return {"job_id": job_id}


@app.get("/api/plan/stream/{job_id}")
def stream(job_id: str):
    q = jobs.get(job_id)
    if q is None:
        raise HTTPException(404, "Không có tác vụ này")

    def events():
        while True:
            try:
                ev = q.get(timeout=15)
            except queue.Empty:
                yield ": ping\n\n"
                continue
            yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"
            if ev["type"] in ("result", "error"):
                jobs.pop(job_id, None)
                return

    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


@app.post("/api/plan/approve")
def approve(body: dict = Body(...)):
    """Kỹ sư bấm Duyệt: chỉ duyệt được Plan đã qua Plan Compiler."""
    plan = body.get("plan") or {}
    errs = compile_plan(plan, TOOLS)
    if errs:
        raise HTTPException(400, {"message": "Plan chưa qua Plan Compiler nên không thể duyệt", "errors": errs})
    plan["approved"] = True
    return plan


@app.post("/api/run")
def run(body: RunBody):
    env = SimEnv(_scenario(body.scenario))
    ctx = Context(env, INCIDENT, use_llm=body.use_llm)
    try:
        trace, status = execute(body.plan, ctx, log=lambda *_: None)
    except PlanRejected as e:
        raise HTTPException(400, str(e))
    return {
        "trace": trace, "status": status, "audit": env.audit, "llm_calls": ctx.llm_calls,
        "pool": {"active": env.active, "max": env.max, "usage_pct": round(100 * env.active / env.max, 1)},
    }


@app.post("/api/repeat")
def repeat(body: RunBody):
    sigs, path = [], []
    for _ in range(max(1, min(body.n, 50))):
        env = SimEnv(_scenario(body.scenario))
        ctx = Context(env, INCIDENT, use_llm=body.use_llm)
        try:
            trace, _ = execute(body.plan, ctx, log=lambda *_: None)
        except PlanRejected as e:
            raise HTTPException(400, str(e))
        sigs.append(json.dumps([(e["id"], e.get("outputs"), e.get("result")) for e in trace], sort_keys=True))
        path = [e["id"] for e in trace]
    return {"n": len(sigs), "same": sigs.count(sigs[0]), "path": path}


# ---------- Màn "Sự cố": Executor chạy trực tiếp, phát từng bước qua SSE ----------
runs = {}


class IncidentBody(BaseModel):
    plan: dict
    scenario: str = "idle"
    use_llm: bool = False
    gate: bool = False
    speed: float = 1.0


@app.post("/api/incident/start")
def incident_start(body: IncidentBody):
    scenario = _scenario(body.scenario)
    run_id = uuid.uuid4().hex[:8]
    state = {"q": queue.Queue(), "event": threading.Event(), "approve": None}
    runs[run_id] = state
    q = state["q"]
    speed = max(0.25, min(body.speed, 8.0))

    def work():
        env = SimEnv(scenario)
        ctx = Context(env, INCIDENT, use_llm=body.use_llm)
        q.put({"type": "start", "scenario": scenario, "snapshot": env.snapshot()})

        def on_step(entry):
            q.put({"type": "step", "entry": entry, "snapshot": env.snapshot()})
            time.sleep((2.2 if entry["type"] == "event" else 1.3) / speed)

        def gate_fn(step, args):
            state["approve"] = None
            state["event"].clear()
            q.put({"type": "await_confirm", "step": step["id"], "tool": step["tool"], "args": args,
                   "description": step["description"]})
            state["event"].wait(timeout=300)
            return bool(state["approve"])

        try:
            trace, status = execute(body.plan, ctx, log=lambda *_: None, on_step=on_step,
                                    gate=gate_fn if body.gate else None)
            q.put({"type": "end", "status": status, "audit": env.audit, "llm_calls": ctx.llm_calls,
                   "snapshot": env.snapshot()})
        except PlanRejected as e:
            q.put({"type": "error", "text": str(e)})
        except Exception as e:  # noqa: BLE001 - báo lỗi về giao diện
            q.put({"type": "error", "text": f"{type(e).__name__}: {e}"})

    threading.Thread(target=work, daemon=True).start()
    return {"run_id": run_id}


@app.get("/api/incident/stream/{run_id}")
def incident_stream(run_id: str):
    st = runs.get(run_id)
    if st is None:
        raise HTTPException(404, "Không có lần chạy này")

    def events():
        while True:
            try:
                ev = st["q"].get(timeout=15)
            except queue.Empty:
                yield ": ping\n\n"
                continue
            yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"
            if ev["type"] in ("end", "error"):
                runs.pop(run_id, None)
                return

    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


@app.post("/api/incident/{run_id}/confirm")
def incident_confirm(run_id: str, body: dict = Body(...)):
    st = runs.get(run_id)
    if st is None:
        raise HTTPException(404, "Không có lần chạy này")
    st["approve"] = bool(body.get("approve"))
    st["event"].set()
    return {"ok": True}


# ---------- Màn "Chuẩn bị": phát lại Planner đã ghi, sửa Plan, chạy thử, duyệt ----------
@app.get("/api/replay")
def replay():
    p = DEMO / "replays" / "planner_v2_recorded.json"
    if not p.exists():
        raise HTTPException(404, "Chưa có bản ghi Planner (chạy: python3 demo/record_replay.py)")
    return json.loads(p.read_text(encoding="utf-8"))


@app.post("/api/plan/check")
def plan_check(body: dict = Body(...)):
    try:
        return {"errors": compile_plan(body.get("plan") or {}, TOOLS)}
    except Exception as e:  # noqa: BLE001 - Plan đang sửa dở có thể thiếu trường
        return {"errors": [{"step": None, "kind": "fix", "msg": f"Plan chưa hợp lệ: {type(e).__name__}: {e}"}]}


@app.post("/api/plan/options")
def plan_options(body: dict = Body(...)):
    """Các lựa chọn hợp lệ khi kỹ sư sửa bước điều kiện: giá trị đo (dạng số) mà bước đó được phép dùng."""
    steps = (body.get("plan") or {}).get("steps") or []
    done = {s["id"]: s for s in steps if s.get("tool")}
    refs = {}
    for s in steps:
        if s.get("type") == "condition":
            try:
                _, rs = planner.data_menu(steps, s["id"], done)
                refs[s["id"]] = [r for r, t in rs if t == "number"]
            except Exception:  # noqa: BLE001
                refs[s["id"]] = []
    return {"refs": refs, "ops": [">", ">=", "<", "<=", "==", "!="], "step_ids": [s["id"] for s in steps]}


@app.post("/api/plan/dryrun")
def plan_dryrun(body: dict = Body(...)):
    """Chạy thử Plan (chưa duyệt) trong hộp cát trên cả 4 kịch bản và so với chuỗi công cụ mà TSG yêu cầu."""
    plan = dict(body.get("plan") or {})
    plan["approved"] = True
    results = []
    for sc, cfg in SCENARIOS.items():
        env = SimEnv(sc)
        ctx = Context(env, INCIDENT, use_llm=False)
        try:
            trace, status = execute(plan, ctx, log=lambda *_: None)
        except Exception as e:  # noqa: BLE001
            results.append({"scenario": sc, "desc": cfg["mo_ta"], "error": f"{type(e).__name__}: {e}", "match": False,
                            "expect_tools": cfg["expect_tools"]})
            continue
        tools = [e["tool"] for e in trace if e["type"] == "action"]
        snap = env.snapshot()
        results.append({
            "scenario": sc, "desc": cfg["mo_ta"], "path": [e["id"] for e in trace], "tools": tools, "status": status,
            "expect_tools": cfg["expect_tools"], "pool": snap["usage_pct"],
            "match": status == "completed" and tools == cfg["expect_tools"],
        })
    return {"results": results}


if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{full_path:path}")
    def spa(full_path: str):
        f = (DIST / full_path).resolve()
        inside = f.is_relative_to(DIST.resolve())  # chặn đường dẫn dạng ../ đọc file ngoài thư mục giao diện
        return FileResponse(f if inside and f.is_file() else DIST / "index.html")
