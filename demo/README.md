# Demo mô phỏng Planner / Executor (lấy cảm hứng từ LLexus)

Bản demo **đơn giản hóa**, viết lại từ mô tả của bài báo LLexus (Microsoft, 2024) — **không phải** bản tái hiện hệ thống của Microsoft và không kết nối hệ thống thật. Kịch bản nghẽn Database Connection Pool là giả định do báo cáo xây dựng.

## Yêu cầu

- Python 3.12 (chỉ dùng thư viện chuẩn, không cần `pip install`).
- [Ollama](https://ollama.com) đang chạy cục bộ với model `qwen2.5:7b-instruct` (`ollama pull qwen2.5:7b-instruct`, khoảng 4,7GB, vừa GPU 8GB). Có thể đổi model bằng biến môi trường `DEMO_MODEL`.
- Demo gọi Ollama ở cổng 11434. Nếu cổng này đang do một Ollama khác giữ (ví dụ container Docker của dự án khác), model phải được tải vào đúng bản đó: `docker exec <tên container> ollama pull qwen2.5:7b-instruct`. Kiểm tra bằng `curl localhost:11434/api/tags`.

## Các lệnh (chạy từ thư mục gốc của dự án)

```bash
# Planner: TSG -> Plan (có Plan Compiler + tự kiểm tra bằng LLM + kỹ sư duyệt). Mất khoảng 1-6 phút.
python3 demo/main.py plan --tsg demo/tsg/db_pool_v1.md   # TSG có bước chưa có công cụ -> Planner phản hồi cho kỹ sư
python3 demo/main.py plan --tsg demo/tsg/db_pool_v2.md   # TSG đã sửa; cuối cùng hỏi "Duyệt Plan này? [y/N]"

# Plan Compiler kiểm tra một Plan
python3 demo/main.py check --plan demo/plans/saved_plan.json

# Executor chạy Plan đã duyệt trên môi trường giả lập; --html xuất lưu đồ + dòng thời gian ra demo/out/
python3 demo/main.py run --plan demo/plans/saved_plan.json --scenario idle --html
#   kịch bản: idle | no_idle | unresolved | healthy

# Chạy lại nhiều lần để kiểm tra tính xác định của Executor
python3 demo/main.py repeat --scenario idle -n 10
```

Không dùng `--yes` khi trình diễn: cờ này tự duyệt Plan mà không có kỹ sư đọc, chỉ để chạy thử.

## Giao diện web (khuyến nghị khi trình bày)

Thay vì gõ từng lệnh, chạy `bash webdemo/start.sh` rồi mở `http://localhost:8001` (xem `CLAUDE.md`, mục "Web demo"). Có hai màn: **Sự cố xảy ra** (chỉ số xấu đi, Agent tự chạy Plan, không cần Ollama) và **Chuẩn bị** (phát lại bản ghi một lần chạy Planner thật, kỹ sư sửa Plan, chạy thử, duyệt). Bản ghi Planner nằm ở `demo/replays/planner_v2_recorded.json`; ghi lại bản mới bằng `python3 demo/record_replay.py` (cần Ollama, mất vài phút mỗi lần thử).

## Kịch bản trình diễn bằng dòng lệnh (~5 phút)

1. Mở `demo/tsg/db_pool_v1.md`, chạy Planner: Compiler/LLM phát hiện bước "xóa cache Redis" chưa có công cụ → phản hồi cho người viết TSG (vòng lặp Human-in-the-loop).
2. Sửa TSG (bỏ bước đó, thành `db_pool_v2.md`), chạy lại Planner → kỹ sư xem Plan được in ra, chú ý các bước rủi ro cao và kiểm tra nhánh/điều kiện trước khi duyệt.
3. Chạy Executor với Plan đã duyệt (`saved_plan.json`) trên kịch bản `idle`, mở file HTML trong `demo/out/` và bấm "Chạy" để xem từng bước.
4. Đổi kịch bản (`no_idle`, `unresolved`, `healthy`) để thấy các nhánh khác của cùng một Plan.
5. Chạy `repeat -n 10` để chứng minh Executor đi cùng một đường qua mỗi lần chạy.

## Thành phần

| File | Vai trò |
|---|---|
| `planner.py` | Chọn công cụ → dựng khung Plan → điền chi tiết từng bước; mỗi bước được Plan Compiler kiểm tra, lỗi sửa được thì chạy lại kèm lý do; lỗi thiếu công cụ thì phản hồi kỹ sư |
| `compiler.py` | Plan Compiler: kiểm tra bằng quy tắc cố định (bước đến được, có đường kết thúc, tham số đủ và đúng kiểu, dữ liệu lấy từ bước chắc chắn đã chạy trước) |
| `executor.py` | Chạy Plan xác định, có kho trạng thái; từ chối chạy Plan chưa được duyệt hoặc không qua Compiler |
| `tools.py`, `env.py` | Danh mục công cụ đã đăng ký và môi trường giả lập (pool, phiên DB, đồng hồ giả lập) |
| `llm.py` | Gọi Ollama cục bộ, ép đầu ra theo JSON schema |
| `viz.py` | Xuất lưu đồ + dòng thời gian thành HTML độc lập |
| `tsg/`, `plans/saved_plan.json` | TSG đầu vào; Plan đã được kỹ sư duyệt dùng cho Executor |

## Kết quả quan sát khi chạy với Qwen2.5 7B (trên máy phát triển)

- Executor: 10/10 lần chạy lại cho cùng đường đi và kết quả; chỉ gọi LLM 1 lần (semantic tool `identify_service`), không dùng LLM để quyết định luồng.
- Planner: chạy mất khoảng 1-6 phút, 14–60 lần gọi LLM tùy lần chạy; **kết quả không ổn định**. Có lần không dựng được khung hợp lệ phải thử lại, có lần Plan qua được Plan Compiler nhưng vẫn sai ngữ nghĩa (ví dụ bỏ nhánh "không phải nghẽn pool → leo thang", hoặc bỏ bước kiểm tra "có phiên treo?"), và bước tự kiểm tra bằng LLM của model 7B không bắt được các lỗi này. Vì vậy Plan phải được kỹ sư đọc kỹ trước khi duyệt; Plan dùng cho Executor trong demo là Plan đã được kỹ sư duyệt (`saved_plan.json`).
- Khác bài báo: demo dùng model nhỏ chạy cục bộ thay GPT-4-Turbo; một nhánh rẽ chỉ có hai hướng đúng/sai; Plan Compiler của demo là phiên bản rút gọn.
