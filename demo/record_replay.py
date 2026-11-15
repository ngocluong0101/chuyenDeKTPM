"""Ghi lại MỘT lần chạy Planner thật (Qwen qua Ollama) để phát lại trên giao diện web (Màn "Chuẩn bị").

  python3 demo/record_replay.py [--tries 8] [--want flawed|any]

--want flawed (mặc định): chỉ nhận lần chạy cho ra Plan hợp lệ theo Plan Compiler nhưng chạy thử trên 4 kịch bản
thì lệch yêu cầu của TSG (đúng loại lỗi ngữ nghĩa cần kỹ sư phát hiện). --want any: nhận lần hợp lệ đầu tiên.
"""
import argparse
import datetime
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import llm  # noqa: E402
import planner  # noqa: E402
from env import INCIDENT, SCENARIOS, SimEnv  # noqa: E402
from executor import execute  # noqa: E402
from tools import Context  # noqa: E402


def dry_run(plan):
    p = dict(plan)
    p["approved"] = True
    out = []
    for sc, cfg in SCENARIOS.items():
        env = SimEnv(sc)
        ctx = Context(env, INCIDENT, use_llm=False)
        try:
            trace, status = execute(p, ctx, log=lambda *_: None)
        except Exception as e:  # noqa: BLE001
            out.append({"scenario": sc, "error": f"{type(e).__name__}: {e}", "match": False})
            continue
        tools = [e["tool"] for e in trace if e["type"] == "action"]
        out.append({"scenario": sc, "path": [e["id"] for e in trace], "tools": tools, "status": status,
                    "expect_tools": cfg["expect_tools"], "match": status == "completed" and tools == cfg["expect_tools"]})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tries", type=int, default=8)
    ap.add_argument("--want", choices=["flawed", "any"], default="flawed")
    args = ap.parse_args()
    if not llm.available():
        sys.exit(f"Không thấy model '{llm.MODEL}' trong Ollama")

    tsg_path = os.path.join(HERE, "tsg", "db_pool_v2.md")
    with open(tsg_path, encoding="utf-8") as f:
        tsg = f.read()

    for i in range(1, args.tries + 1):
        llm.SEED_BASE["value"] = 1000 * i            # mỗi lần thử một hạt giống khác
        llm.TEMP_FLOOR["value"] = 0.0 if i == 1 else 0.25  # lần 1 xác định, các lần sau có độ ngẫu nhiên nhẹ
        log, t0 = [], time.time()
        planner.OUT["fn"] = lambda m: log.append({"t": round(time.time() - t0, 1), "text": m})
        res = planner.build_plan(tsg, "db_pool_v2.md")
        dur = round(time.time() - t0)
        planner.OUT["fn"] = lambda m: print(m, flush=True)
        plan = res["plan"]
        valid = bool(plan) and not res["tsg_feedback"] and not res["remaining"]
        results = dry_run(plan) if valid else []
        flawed = valid and not all(r["match"] for r in results)
        print(f"lần {i}: hợp lệ={valid} lệch_TSG={flawed} ({dur}s, {res['llm_calls']} lần gọi LLM)", flush=True)
        if not valid or (args.want == "flawed" and not flawed):
            continue
        plan["approved"] = False
        out = {
            "recorded_at": datetime.datetime.now().isoformat(timespec="seconds"),
            "model": llm.MODEL, "tsg_name": "db_pool_v2.md", "tsg": tsg,
            "duration_s": dur, "llm_calls": res["llm_calls"], "log": log, "plan": plan, "dryrun": results,
        }
        os.makedirs(os.path.join(HERE, "replays"), exist_ok=True)
        path = os.path.join(HERE, "replays", "planner_v2_recorded.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2)
        print(f"Đã ghi {path}", flush=True)
        return
    print("Không ghi được lần chạy nào thỏa điều kiện; thử tăng --tries hoặc dùng --want any", flush=True)


if __name__ == "__main__":
    main()
