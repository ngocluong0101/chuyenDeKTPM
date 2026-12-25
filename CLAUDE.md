# CLAUDE.md

File này cung cấp hướng dẫn cho Claude Code (claude.ai/code) khi làm việc với mã nguồn trong repository này.

## Repository này là gì

Đây **không phải một codebase phần mềm** — đây là thư mục làm việc của một bài tập lớn môn học ("Báo cáo bài tập lớn — Chuyên đề Kỹ thuật phần mềm", Đại học Thủy Lợi, Khoa Công nghệ thông tin). Không có build system, package manager, linter hay test suite nào; không có gì để biên dịch hay chạy ngoài bộ slide tĩnh được mô tả bên dưới.

- **Đề tài:** "Nghiên cứu ứng dụng AI Agent trong quản lý và xử lý sự cố phần mềm".
- **Sinh viên:** Trần Ngọc Lương — 2351170604 — lớp 65KTPM.
- **GVHD:** TS. Lê Nguyễn Tuấn Thành.
- **Lưu ý về phạm vi:** đây là một nghiên cứu học thuật/lý thuyết (literature review + đề xuất kiến trúc logic + phân tích case study). GVHD yêu cầu có **demo**: chỉ là prototype mô phỏng đơn giản hóa trong `demo/` (xem bên dưới), không phải hệ thống thật. Đây **không phải** là xây dựng hệ thống production, **không phải** dự án fine-tune LLM, và **không liên quan** đến sinh mã nguồn/sửa bug tĩnh/sinh kiểm thử tự động — không để công việc trôi theo hướng đó.

## Khung nội dung của toàn bộ báo cáo: Vấn đề → Giải pháp → Triển khai

GVHD yêu cầu **cả bài báo cáo** đi theo khung 3 phần lớn này (không phải mỗi mục nhỏ đều lặp lại 3 bước):

1. **Vấn đề / What** — bài toán, vấn đề cụ thể đang cần giải quyết là gì.
2. **Giải pháp / How** — cách tiếp cận / giải pháp đề xuất để giải quyết vấn đề đó.
3. **Triển khai / Implement** — triển khai cụ thể ra sao (kiến trúc, công cụ, các bước thực hiện, hoặc cách LLexus/kịch bản Use Case hiện thực hóa giải pháp đó).

Ba phần này là **xương sống** (ứng với Phần I, III, IV trong bố cục bên dưới); được phép thêm một số mục phụ (cơ sở lý thuyết ở Phần II, đánh giá/kết luận ở Phần V) nhưng không để chúng lấn át ba phần chính.

**Cấm:** lặp lại bộ ba Vấn đề / Giải pháp / Triển khai bên trong từng mục nhỏ (đã từng viết mục Cơ sở lý thuyết theo kiểu đó và bị người dùng bác — quá thừa). Mỗi phần lớn chỉ cần mạch văn riêng phù hợp với vai trò của nó.

**Mục Cơ sở lý thuyết** (khái niệm nền) không theo khung 3 bước. Mỗi khái niệm chỉ trả lời ba câu hỏi:
- Khái niệm này là gì?
- Nó hoạt động như thế nào?
- Những thành phần nào của nó liên quan đến đề tài?

Chỉ nêu khái niệm thật sự cần cho các phần sau; không viết dàn trải kiểu literature review.

**Bố cục báo cáo (đã chốt, 5 phần):**

| Phần | Vai trò | Nội dung |
|---|---|---|
| I. Tổng quan đề tài | **Vấn đề** | Lý do chọn đề tài (TSG dài/khó đọc, MTTM kéo dài...), mục tiêu, phạm vi, phương pháp, cấu trúc báo cáo |
| II. Cơ sở lý thuyết | Mục phụ | Quản lý sự cố, Observability, AI Agent — mỗi khái niệm trả lời 3 câu hỏi nêu trên |
| III. Giải pháp | **Giải pháp** | Mô hình Planner/Executor của LLexus, Plan dạng lưu đồ, Human-in-the-loop, áp dụng cho các khâu xử lý sự cố (nhận cảnh báo → log/metrics → phân tích/đề xuất → báo cáo) |
| IV. Triển khai | **Triển khai** | Kiến trúc cụ thể, công cụ/luồng dữ liệu, case study (vd. nghẽn DB Connection Pool) chạy xuyên suốt kiến trúc |
| V. Đánh giá và kết luận | Mục phụ | Đánh giá kết quả, rủi ro ảo giác, phân quyền, giới hạn & hướng mở rộng, kết luận |

Bố cục này đã chốt; muốn đổi số phần hay thứ tự thì hỏi người dùng trước. Cả 5 phần đã có bản nháp đầy đủ trong `README.md` — khi người dùng yêu cầu sửa thì sửa tại chỗ, không viết lại từ đầu. Không để Phần III và IV lặp ý nhau: III nói *cái gì/vì sao* ở mức logic, IV nói *cụ thể làm thế nào* (công cụ, luồng dữ liệu, kịch bản). Mô hình LLexus (Planner/Executor) thuộc III, không đưa vào II.

**Tiến độ (cập nhật 2026-12-10):** cả 5 phần đã có bản nháp trong `README.md` (I–V, kèm mục 1.5, mục 4.4 mô tả demo và danh mục tài liệu tham khảo); demo trong `demo/` và web demo đầy đủ (hai màn "Sự cố" và "Chuẩn bị") trong `webdemo/` đã chạy được; đang chờ người dùng duyệt. Việc còn lại là sửa theo góp ý và người dùng tự copy sang Word/PDF.

**Nội dung giả định/đề xuất riêng của báo cáo** (không phải kết quả của bài báo — luôn ghi chú rõ trong văn bản): kịch bản nghẽn DB Connection Pool ở 4.3.2; các nguyên tắc phân quyền ở 5.3; hướng mở rộng ngoài bài báo ở 5.4 (lọc cảnh báo, RCA, sinh postmortem); khái niệm Observability ở 2.2 và cách gọi "Memory" ở 2.3. Bài báo ghi tên case study không nhất quán ở Bảng 2 ($1,71): văn bản nói "Network Link" nhưng bảng đề "Backup Stopped" — báo cáo gán theo tên bảng.

## Tài liệu tham khảo cốt lõi

Toàn bộ báo cáo được xây dựng dựa trên một bài báo nguồn chính:

- `Nghiên cứu khoa học/AI agent system for incident management.pdf` — **"LLexus: an AI agent system for incident management"** (Las-Casas, Kumbhare, Fonseca, Agarwal — Microsoft, 2024). LLexus tách việc xử lý sự cố thành một **Planner** (ngoại tuyến, dựa trên LLM, sinh ra một Plan dạng lưu đồ từ Troubleshooting Guide/TSG, có Human-in-the-loop duyệt lại) và một **Executor** (trực tuyến, chạy Plan đã được duyệt một cách xác định đối với sự cố thật; LLM chỉ được dùng *trong phạm vi một bước* qua semantic tool, không dùng để quyết định luồng giữa các bước).

Khi thêm hoặc kiểm tra bất kỳ số liệu/luận điểm nào trong repo này, hãy đối chiếu lại với file PDF này thay vì dựa vào kiến thức chung — rất dễ mắc lỗi tinh vi (ví dụ: bài báo dùng **MTTM — Mean Time To Mitigate**, không bao giờ dùng MTTR; LLexus thực hiện *mitigation* (khắc phục tạm), không làm root-cause analysis — bài báo nói rõ đây là một quá trình tách biệt). Nên đọc lại các trang liên quan bằng công cụ `Read` (file PDF có 14 trang) thay vì dựa vào trí nhớ về một bản tóm tắt trước đó.

**Về mức độ mở rộng tài liệu tham khảo:** LLexus chỉ đóng vai trò tài liệu tham khảo/minh họa chính, không phải là ràng buộc duy nhất của toàn bộ đề tài. Có thể bổ sung thêm một chút nguồn khác (ví dụ thực tiễn Google SRE, khái niệm Incident Management/Observability chuẩn ngành) khi cần làm rõ cơ sở lý thuyết — nhưng chỉ bổ sung **ở mức tối thiểu, vừa đủ**. Không chủ động đi tìm, tổng hợp hay đọc thêm nhiều bài báo/nguồn mới một cách rộng rãi nếu không được yêu cầu cụ thể — việc đó tốn thời gian và không phải trọng tâm của bài tập lớn này.

## Sơ đồ file

| Đường dẫn | Vai trò |
|---|---|
| `README.md` | Bản nháp Markdown của **toàn bộ báo cáo** — hiện là nguồn chân lý duy nhất cho nội dung bài tập lớn (file PDF báo cáo cũ `Chuyên đề KTPM.pdf` đã bị người dùng chủ động xóa để tránh Claude đọc lại bản cũ rồi làm lệch hướng). Dùng để soạn nội dung rồi người dùng tự copy-paste sang Word/PDF khi nộp. Giữ văn phong cô đọng (đúng kiểu gạch đầu dòng của sinh viên, không viết văn học thuật dài dòng) và mọi luận điểm đều phải truy nguyên được về bài báo LLexus. |
| `Nghiên cứu khoa học/` | Chứa file PDF bài báo tham khảo. |
| `images/` | Hình minh họa chèn vào `README.md`: `kien-truc-4-1.png` (Hình 4.1), `demo-su-co-4-2.png` và `demo-chay-thu-4-3.png` (Hình 4.2–4.3, ảnh chụp web demo; đổi giao diện thì chụp lại). Với Hình 4.1, file `.svg` cùng tên là bản gốc: sửa SVG rồi xuất lại PNG bằng `google-chrome --headless=new --force-device-scale-factor=2 --window-size=<rộng>,<cao> --screenshot=<file>.png <file>.svg`, sau đó mở PNG kiểm tra bằng mắt. |
| `demo/` | Demo mô phỏng Planner/Executor bằng Python (chỉ thư viện chuẩn) + Ollama cục bộ (`qwen2.5:7b-instruct`, miễn phí), chạy kịch bản nghẽn DB Connection Pool trên môi trường giả lập. Xem `demo/README.md` để biết lệnh chạy và kịch bản trình diễn. Được mô tả ở mục 4.4 của `README.md` gốc. |
| `webdemo/` | Web demo đầy đủ (FastAPI + React/Vite) bọc quanh `demo/`: chạy `bash webdemo/start.sh` rồi mở `http://localhost:8001`. Xem mục "Web demo" bên dưới. |
| `slides/index.html` | Bộ slide 13 trang (16:9) độc lập, thuần HTML/CSS/JS, không cần build. Trình bày theo **đề tài**, LLexus chỉ là mô hình tham khảo (người dùng không muốn slide thành bài thuyết trình lại paper). Nhãn phần theo 5 phần báo cáo: 01 Vấn đề (2 quản lý sự cố là gì, 3 xử lý thủ công chậm ở đâu, 4 vì sao LLM tự đọc TSG thất bại) → 02 Cơ sở lý thuyết (5 AI Agent là gì) → 03 Giải pháp (6 Agent giúp gì ở từng khâu, 7 Planner/Executor, 8 Planner + Human-in-the-loop, 9 Plan, 10 Executor) → 04 Triển khai (11 kiến trúc) → 05 Đánh giá và kết luận (12 rủi ro/phân quyền/giới hạn) → 13 cảm ơn. GVHD: slide chỉ trình bày nội dung, không đưa bảng công cụ/chi tiết kỹ thuật. Người dùng đã chủ động bỏ, **không thêm lại** nếu không được yêu cầu: slide demo (demo chạy trực tiếp sau slide 11), mục "ngoài phạm vi", slide mục tiêu, slide so sánh các hướng dùng LLM, slide chi phí, slide 3 case study của bài báo, slide case study DB Connection Pool, slide bảng danh mục công cụ, slide "hai luồng phối hợp" toàn chữ, slide kết luận (lời chốt nói ở cuối slide 12), hàng "hướng mở rộng" ở slide 6, ý RCA ở slide 2. Chi phí và case study bài báo nằm ở phần câu hỏi phản biện, kịch bản DB pool nằm ở ghi chú chạy demo trong `LLexus.md`. Chân slide để ngắn (khoảng 55 ký tự) để không bị nút chuyển trang che. |
| `LLexus.md` | Lời thuyết trình tiếng Việt cho `slides/index.html`, mỗi slide một mục, kèm phần tóm tắt trích dẫn bài báo và câu hỏi phản biện dự kiến. Giữ số lượng/thứ tự slide khớp với file HTML. |

## Demo (`demo/`)

- Chạy từ thư mục gốc: `python3 demo/main.py {plan|run|repeat|check}`; chi tiết trong `demo/README.md`. Cần Ollama đang chạy với model `qwen2.5:7b-instruct` (đổi bằng biến `DEMO_MODEL`); không cần API trả phí.
- Là bản **đơn giản hóa viết lại từ mô tả của bài báo**, không phải code của LLexus (bài báo không kèm mã nguồn) — luôn nói rõ như vậy trong báo cáo/thuyết trình. Kịch bản DB Connection Pool và môi trường giả lập do báo cáo tự xây dựng.
- Kết quả quan sát thật (không được nói quá): Executor xác định (10/10 lần chạy giống nhau, chỉ 1 lần gọi LLM); Planner dùng model 7B **không ổn định** — Plan có thể qua Plan Compiler nhưng vẫn sai ngữ nghĩa, nên Plan dùng cho Executor là `plans/saved_plan.json` (đã được kỹ sư duyệt). Không dùng `--yes` khi trình diễn.
- Khi sửa code demo: chạy lại `check`, `run` cho 4 kịch bản (`idle`, `no_idle`, `unresolved`, `healthy`) và `repeat`; sửa `viz.py` thì mở file HTML trong `demo/out/` bằng trình duyệt để kiểm tra bằng mắt. Thư mục `demo/out/` là đầu ra sinh tự động, không phải mã nguồn.

## Web demo (`webdemo/`)

- Chạy: `bash webdemo/start.sh` (tự tạo venv `.venv`, `pip install` FastAPI/uvicorn, `npm install` + `npm run build` frontend, rồi bật server) → mở `http://localhost:8001` (đổi cổng: `PORT=8080 bash webdemo/start.sh`). Cần Ollama chạy (`ollama serve`) với `qwen2.5:7b-instruct`; không có Ollama thì chỉ dùng được nút "Dùng Plan đã duyệt sẵn" + Executor (và tắt tùy chọn semantic tool dùng LLM).
- Backend `webdemo/backend/app.py` **dùng lại nguyên** `demo/` (không viết lại logic): `planner.build_plan()` (tách khỏi CLI; log qua `planner.OUT`), `executor.execute()`, `compiler.compile_plan()`. API: `/api/meta`, `/api/tsg`, `/api/plan/saved`, `/api/plan/generate` + `/api/plan/stream/{job}` (SSE log), `/api/plan/approve`, `/api/run`, `/api/repeat`, và cho giao diện mới: `/api/incident/start` + `/api/incident/stream/{run}` (Executor phát từng bước qua SSE, có chốt chờ xác nhận) + `/api/incident/{run}/confirm`, `/api/replay` (bản ghi Planner), `/api/plan/check|options|dryrun` (kiểm tra, lựa chọn khi sửa, chạy thử Plan trên 4 kịch bản). Chỉ cho một Planner live chạy tại một thời điểm.
- Frontend `webdemo/frontend/src/` (React 18 + Vite, JS thuần), giao diện bảng điều khiển vận hành tối màu, **hai màn** (`App.jsx` chuyển tab, giữ trạng thái):
  1. `IncidentPage.jsx` "Sự cố xảy ra": bấm *Gây sự cố* → chỉ số pool/độ trễ/lỗi (`MetricCard.jsx`, SVG thuần) xấu đi, cảnh báo nổ, Executor chạy trực tiếp (lưu đồ `FlowChart.jsx` + nhật ký Agent), biểu đồ hồi phục; 4 kịch bản, chỉnh tốc độ, tùy chọn *chốt xác nhận bước rủi ro cao* (là **đề xuất của báo cáo**, mục 5.3 — luôn ghi nhãn như vậy). Chạy được hoàn toàn không cần Ollama.
  2. `PreparePage.jsx` "Chuẩn bị": phát lại **bản ghi sẵn** một lần chạy Planner thật (`demo/replays/planner_v2_recorded.json`, tạo bằng `python3 demo/record_replay.py`), kỹ sư rà soát/sửa Plan (đổi điều kiện, nhánh, ghi chú, thêm bước điều kiện), chạy thử Plan trên 4 kịch bản so với `expect_tools` của TSG (trong `demo/env.py`), rồi Duyệt; Plan đã duyệt chính là Plan màn 1 dùng. Sinh Plan live bằng Ollama chỉ là tùy chọn phụ.
- Bản ghi Planner phải được ghi nhãn **"ghi sẵn"** trên giao diện và trong báo cáo (không giả làm sinh live). Muốn đổi bản ghi: chạy lại `record_replay.py` rồi cập nhật `presenter_notes` trong file JSON cho khớp Plan mới.
- Lưu ý về Planner: nhiệt độ 0 nên **xác định hoàn toàn** — thử lại cho đúng kết quả cũ. Đã thêm `llm.TEMP_FLOOR`/`llm.SEED_BASE`: lần thử thứ 2, 3 trong `build_plan` dùng nhiệt độ 0,3 và web dùng hạt giống ngẫu nhiên mỗi lần bấm, nên bấm lại sẽ ra kết quả khác. Dev: chạy backend (`.venv/bin/uvicorn backend.app:app --port 8001` trong `webdemo/`) và `npm run dev` trong `webdemo/frontend` (cổng 5173, proxy `/api`).
- Giữ nguyên các quy ước của `demo/`: Plan chỉ được `approved=true` khi kỹ sư bấm Duyệt (server còn kiểm tra qua Plan Compiler); Executor từ chối Plan chưa duyệt. Lần chạy Executor đầu tiên có thể chậm vì Ollama nạp model.
- Khi sửa web demo: build lại (`npm run build`) và kiểm tra bằng trình duyệt thật, cả đường Planner lẫn đường "Plan đã duyệt sẵn"; `webdemo/frontend/dist`, `node_modules`, `.venv` là sinh tự động, không phải mã nguồn.

## Chạy bộ slide

Không cần build — mở trực tiếp, hoặc chạy local server:

```bash
cd slides
python3 -m http.server 8000
# mở http://localhost:8000
```

Double-click `index.html` cũng chạy được (chỉ load font từ Google Fonts qua mạng; mọi thứ khác đều inline).

### Quy ước của bộ slide (`slides/index.html`)

- "Stage" cố định 1920×1080, tự scale theo viewport bằng JS (`fitStage()`); mỗi slide là một `<section class="slide">` được bật/tắt qua class `.active`, điều hướng bằng phím mũi tên / nút bấm trên màn hình (xem `<script>` inline ở cuối file).
- Ba tông nền qua class cấp slide: `.dark` (navy `#11161d`), `.light` (ivory `#f6f4ef`), `.accent` (amber `#f2a541`, dành cho slide statement; hiện không slide nào dùng).
- Font chữ: IBM Plex Sans (tiêu đề/nội dung) + JetBrains Mono (nhãn/số liệu/footer), load từ Google Fonts trong `<head>`.
- Các token màu, style card/table/diagram đều được định nghĩa một lần trong CSS custom properties (`:root`) của khối `<style>` — tái sử dụng class có sẵn (`.card`, `.stat-grid`, `.flow-row`, `.node`/`.cond` cho sơ đồ flowchart, `.slide-table`, v.v.) thay vì tự viết inline style mới cho từng slide.
- Mỗi slide nội dung đều theo cùng một khung: `.eyebrow` (nhãn phần) → tiêu đề `h2` → nội dung → `.footer` cố định ở đáy gồm trích dẫn + số trang (`NN / 13`) — giữ nhịp này khi thêm slide mới.
- Sau khi sửa, kiểm tra lại bằng mắt (chạy local server rồi chụp ảnh/mở trình duyệt) thay vì mặc định HTML viết tay sẽ render đúng — các lỗi định vị inline nhỏ (đặc biệt ở sơ đồ flowchart) rất dễ sai mà không báo lỗi gì.

## Quy ước viết văn trong repo này

- Viết bằng tiếng Việt; mọi thuật ngữ tiếng Anh chuyên ngành được giới thiệu một lần kèm nghĩa tiếng Việt và tên gốc tiếng Anh trong ngoặc, ví dụ "nguyên nhân gốc (Root Cause Analysis - RCA)" — giữ cách ghép này khi thêm thuật ngữ mới.
- Phân biệt rõ trung vị (median) và trung bình khi trích số liệu (vd. 815 từ/TSG là **trung vị** của 54 TSG; "~20 năm học vấn" chỉ áp dụng cho **một số** TSG), và ghi chú khi một ý là khái niệm chuẩn ngành hoặc cách diễn đạt của báo cáo chứ không phải của bài báo (vd. "Memory" là cách gọi của báo cáo, bài báo gọi là "state store").
- Tài liệu tham khảo [2]–[5] trong `README.md` (Roy et al., Wei et al., Yao et al., Shinn et al.) được chép lại từ danh mục của bài báo LLexus, chưa tra bản gốc — ghi rõ "trích gián tiếp" và không thêm chi tiết xuất bản mà bài báo không cung cấp.
- Bài báo mới đánh giá sơ bộ (3 case study, chưa chứng minh định lượng mức giảm MTTM) — dùng "nhằm rút ngắn", không viết "đã rút ngắn".
- Giữ luận điểm trong đúng phạm vi những gì LLexus thực sự chứng minh (mitigation thông qua Plan đã duyệt trước) so với đề tài rộng hơn của sinh viên (alerting, RCA, sinh báo cáo postmortem, v.v.) — không để các luận điểm dựa trên bài báo bị overclaim so với những gì bài báo thực sự đề cập.
