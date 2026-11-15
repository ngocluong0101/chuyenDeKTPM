"""Demo mô phỏng Planner/Executor (lấy cảm hứng từ LLexus) cho kịch bản nghẽn Database Connection Pool.

  python3 demo/main.py plan   --tsg demo/tsg/db_pool_v2.md --out demo/out/plan.json
  python3 demo/main.py run    --plan demo/plans/saved_plan.json --scenario idle --html
  python3 demo/main.py repeat --plan demo/plans/saved_plan.json --scenario idle -n 10
  python3 demo/main.py check  --plan demo/plans/saved_plan.json
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import llm  # noqa: E402
from compiler import compile_plan  # noqa: E402
from env import INCIDENT, SCENARIOS, SimEnv  # noqa: E402
from executor import PlanRejected, execute  # noqa: E402
from tools import TOOLS, Context  # noqa: E402

OUT_DIR = os.path.join(HERE, "out")


def load_plan(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def run_once(plan, scenario, use_llm, log):
    env = SimEnv(scenario)
    ctx = Context(env, INCIDENT, use_llm=use_llm)
    trace, status = execute(plan, ctx, log=log)
    return env, ctx, trace, status


def cmd_run(args):
    plan = load_plan(args.plan)
    print(f"Sự cố {INCIDENT['id']}: {INCIDENT['title']}")
    print(f"Kịch bản mô phỏng: {args.scenario} — {SCENARIOS[args.scenario]['mo_ta']}")
    print(f"Plan: {plan['title']}  (approved={plan.get('approved')})\n")
    try:
        env, ctx, trace, status = run_once(plan, args.scenario, not args.no_llm, print)
    except PlanRejected as e:
        print(f"\nExecutor TỪ CHỐI chạy: {e}")
        return 2
    print(f"\nKết thúc: {status}")
    print(f"Pool cuối: {env.active}/{env.max} ({round(100 * env.active / env.max, 1)}%)")
    print("Nhật ký sự cố (audit):")
    for line in env.audit:
        print("  " + line)
    print(f"Số lần Executor gọi LLM: {ctx.llm_calls} (chỉ ở semantic tool; không dùng để quyết định luồng)")
    if args.html:
        import viz
        os.makedirs(OUT_DIR, exist_ok=True)
        path = os.path.join(OUT_DIR, f"run_{args.scenario}.html")
        viz.write_html(plan, trace, status, env.audit, args.scenario, path)
        print(f"\nĐã xuất lưu đồ + dòng thời gian: {path}")
    return 0


def cmd_repeat(args):
    plan = load_plan(args.plan)
    sigs = []
    for _ in range(args.n):
        _, _, trace, _ = run_once(plan, args.scenario, not args.no_llm, lambda *_: None)
        sigs.append(json.dumps([(e["id"], e.get("outputs"), e.get("result")) for e in trace], sort_keys=True))
    same = sigs.count(sigs[0])
    path = " -> ".join(e[0] for e in json.loads(sigs[0]))
    print(f"Chạy {args.n} lần kịch bản '{args.scenario}': {same}/{args.n} lần cho đường đi và kết quả giống hệt nhau")
    print(f"Đường đi: {path}")
    return 0 if same == args.n else 1


def cmd_check(args):
    plan = load_plan(args.plan)
    errs = compile_plan(plan, TOOLS)
    if not errs:
        print("Plan Compiler: Plan hợp lệ (đầy đủ và thực thi được).")
        return 0
    print("Plan Compiler: phát hiện lỗi")
    for e in errs:
        print(f"  - [{e['step'] or 'Plan'}] {e['msg']}")
    return 1


def cmd_plan(args):
    import planner
    if not llm.available():
        print(f"Không thấy model '{llm.MODEL}' trong Ollama. Chạy: ollama pull {llm.MODEL}")
        return 2
    return planner.generate(args.tsg, args.out, assume_yes=args.yes)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("plan", help="Planner: TSG -> Plan, Compiler kiểm tra, kỹ sư duyệt")
    p.add_argument("--tsg", required=True)
    p.add_argument("--out", default=os.path.join(HERE, "out", "plan.json"))
    p.add_argument("--yes", action="store_true", help="tự động duyệt (không hỏi)")
    p.set_defaults(fn=cmd_plan)

    for name, fn, helptext in (("run", cmd_run, "Executor chạy Plan đã duyệt"),
                               ("repeat", cmd_repeat, "Chạy lại nhiều lần để kiểm tra tính xác định")):
        p = sub.add_parser(name, help=helptext)
        p.add_argument("--plan", default=os.path.join(HERE, "plans", "saved_plan.json"))
        p.add_argument("--scenario", choices=list(SCENARIOS), default="idle")
        p.add_argument("--no-llm", action="store_true", help="semantic tool dùng luật thay vì LLM")
        if name == "run":
            p.add_argument("--html", action="store_true", help="xuất lưu đồ + dòng thời gian ra HTML")
        else:
            p.add_argument("-n", type=int, default=10)
        p.set_defaults(fn=fn)

    p = sub.add_parser("check", help="Plan Compiler kiểm tra một Plan")
    p.add_argument("--plan", default=os.path.join(HERE, "plans", "saved_plan.json"))
    p.set_defaults(fn=cmd_check)

    args = ap.parse_args()
    sys.exit(args.fn(args))


if __name__ == "__main__":
    main()
