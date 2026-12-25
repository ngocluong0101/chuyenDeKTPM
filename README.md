**DANH MỤC TỪ VIẾT TẮT**

| Từ viết tắt | Ý nghĩa |
|---|---|
| AI | Artificial Intelligence: trí tuệ nhân tạo |
| API | Application Programming Interface: giao diện lập trình ứng dụng |
| BPMN | Business Process Model and Notation: ký hiệu mô hình hóa quy trình |
| DB | Database: cơ sở dữ liệu |
| DBA | Database Administrator: quản trị viên cơ sở dữ liệu |
| DRI | Designated Response Individual: người phụ trách ứng cứu |
| JSON | JavaScript Object Notation: định dạng trao đổi dữ liệu |
| LLM | Large Language Model: mô hình ngôn ngữ lớn |
| MOP | Method of Procedure: quy trình thao tác |
| MTTM | Mean Time To Mitigate: thời gian khắc phục sự cố |
| RCA | Root Cause Analysis: phân tích nguyên nhân gốc |
| SLM | Small Language Model: mô hình ngôn ngữ nhỏ |
| SRE | Site Reliability Engineer(ing): kỹ sư (kỹ nghệ) độ tin cậy hệ thống |
| TSG | Troubleshooting Guide: tài liệu hướng dẫn xử lý sự cố |

# I. TỔNG QUAN ĐỀ TÀI

## 1.1. Lý do chọn đề tài

Hệ thống phần mềm hiện đại (Microservices, Cloud) ngày càng phức tạp, khiến chi phí thời gian chết (downtime) khi xảy ra sự cố trở nên rất lớn.

Việc xử lý sự cố thủ công hiện nay dựa nhiều vào Tài liệu hướng dẫn xử lý sự cố (Troubleshooting Guide - TSG/Runbook). Theo bài báo *"LLexus: an AI agent system for incident management"* [1] (Las-Casas et al., Microsoft, 2024), chỉ riêng Microsoft đã có hơn 50.000 TSG cho hơn 60.000 kỹ sư (số liệu của Shetty et al., được [1] dẫn lại). Nhiều TSG dài dòng (khảo sát 54 TSG của một nhóm tại Microsoft cho thấy trung vị 815 từ, dài nhất trên 5.500 từ), khó đọc (có TSG đòi hỏi trình độ tương đương ~20 năm học vấn theo thang Flesch-Kincaid) và được cập nhật liên tục (trung vị 8 lần commit, khoảng 19 ngày/lần). Kỹ sư trực phải đọc những tài liệu như vậy giữa lúc dịch vụ đang gián đoạn, khiến thời gian khắc phục sự cố (Mean Time To Mitigate - MTTM) bị kéo dài.

Khác với Chatbot chỉ phản hồi văn bản thông thường, AI Agent có thể suy luận, lập kế hoạch (Planning) và chủ động gọi công cụ (Tool Calling) để truy vấn log, trích xuất metrics và thực hiện hành động xử lý. LLexus áp dụng hướng này cho khâu khắc phục tạm (mitigation): chuyển TSG thành kế hoạch thực thi (plan) dạng lưu đồ thông qua một Planner có con người hiệu đính, rồi để Executor tự động chạy kế hoạch đó khi sự cố xảy ra, nhằm rút ngắn MTTM và hạn chế rủi ro ảo giác (hallucination). Bài báo cho thấy tính khả thi và hiệu quả sơ bộ qua ba case study, chưa chứng minh định lượng mức giảm MTTM; việc tìm nguyên nhân gốc (RCA) được bài báo coi là quá trình riêng.

Việc nghiên cứu đề tài **"Nghiên cứu ứng dụng AI Agent trong quản lý và xử lý sự cố phần mềm"** nhằm tìm ra giải pháp hỗ trợ kỹ sư vận hành chẩn đoán và khắc phục sự cố nhanh hơn, đồng thời vẫn đảm bảo an toàn thông qua cơ chế con người giám sát (Human-in-the-loop).

## 1.2. Mục tiêu nghiên cứu

**Mục tiêu tổng quát:** Nghiên cứu cơ sở lý thuyết và mô hình ứng dụng AI Agent để hỗ trợ tự động hóa các khâu chính trong quy trình quản lý và xử lý sự cố phần mềm.

**Mục tiêu cụ thể:**
- Hệ thống hóa lý thuyết về Quản lý sự cố (Incident Management, Observability) và kiến trúc cốt lõi của AI Agent (LLM, Planning, Tool Calling, Memory).
- Phân tích chu trình xử lý sự cố để xác định các khâu AI Agent có thể hỗ trợ: nhận cảnh báo, thu thập log/metrics, thực hiện khắc phục tạm và ghi nhật ký sự cố.
- Đề xuất kiến trúc logic tham khảo tích hợp công cụ vận hành và cơ chế kiểm duyệt Human-in-the-loop, lấy cảm hứng từ mô hình Planner/Executor của LLexus.
- Phân tích kịch bản tình huống thực tế (Use Case) và xây dựng demo mô phỏng để đánh giá tính khả thi, hiệu quả và các rủi ro đi kèm (ảo giác, thực thi sai).

## 1.3. Đối tượng và phạm vi nghiên cứu

**Đối tượng nghiên cứu:** Chu trình quản lý sự cố phần mềm (Incident Management Lifecycle) và mô hình tác tử trí tuệ nhân tạo (AI Agent).

**Phạm vi nghiên cứu:**
- *Nội dung:* Tập trung vào chuỗi tác vụ: Nhận cảnh báo → Thu thập log/metrics → Phân tích và đề xuất/thực hiện hành động khắc phục tạm → Hỗ trợ lập báo cáo sự cố. Phân tích nguyên nhân gốc (RCA) chỉ được nêu như hướng mở rộng (mục 5.4).
- *Giới hạn:*
  - Đề tài học thuật, tập trung phân tích mô hình và kịch bản logic, kèm một bản demo mô phỏng đơn giản hóa để minh họa; không xây dựng hệ thống production hoàn chỉnh.
  - Không tự huấn luyện (train/fine-tune) mô hình LLM từ đầu mà tập trung vào prompt engineering và tích hợp công cụ.
  - Tập trung riêng vào mảng Vận hành phần mềm (Software Operations/SRE), không trùng lặp với các đề tài tạo mã nguồn, sửa bug tĩnh hay kiểm thử tự động.

## 1.4. Phương pháp nghiên cứu

- **Nghiên cứu tài liệu (Literature Review):** Tổng hợp tài liệu học thuật và bài báo kỹ thuật uy tín, trọng tâm là *"LLexus: an AI agent system for incident management"* (Microsoft, 2024), về Incident Management và LLM Agent.
- **Phân tích và so sánh:** Đối chiếu các hướng dùng LLM trong xử lý sự cố: để LLM đọc TSG và tự xử lý, agent trực tuyến kiểu ReAct, co-pilot/chat và mô hình Planner/Executor của LLexus (mục 3.1).
- **Mô hình hóa (Modeling):** Thiết kế sơ đồ kiến trúc phân tầng thể hiện luồng dữ liệu và tương tác giữa Agent với hệ thống giám sát, tham khảo mô hình tách Planner (ngoại tuyến) / Executor (trực tuyến) của LLexus.
- **Nghiên cứu trường hợp (Case Study):** Phân tích từng bước hoạt động của Agent qua một kịch bản sự cố điển hình: nghẽn Database Connection Pool.
- **Xây dựng demo (Prototype):** Cài đặt bản mô phỏng đơn giản hóa của mô hình Planner/Executor, chạy kịch bản trên bằng mô hình ngôn ngữ nhỏ chạy cục bộ (Ollama) và môi trường giả lập, để kiểm chứng tính khả thi và quan sát rủi ro.

## 1.5. Đóng góp của báo cáo

- Trình bày hướng giải quyết của LLexus theo khung Vấn đề → Giải pháp → Triển khai, đối chiếu khâu nào bài báo hỗ trợ, khâu nào chưa (mục 3.4).
- Xây dựng kịch bản giả định nghẽn Database Connection Pool chạy xuyên suốt kiến trúc (mục 4.3.2).
- Xây dựng bản demo mô phỏng đơn giản hóa mô hình Planner/Executor bằng mô hình ngôn ngữ cục bộ, kèm giao diện web (mục 4.4).
- Ghi nhận từ demo: Plan qua được Plan Compiler vẫn có thể sai ngữ nghĩa (mục 4.4, 5.2).
- Đề xuất các nguyên tắc phân quyền cho Agent (mục 5.3).

## 1.6. Cấu trúc của báo cáo chuyên đề

Báo cáo đi theo khung Vấn đề → Giải pháp → Triển khai:

- **Phần I — Tổng quan đề tài (Vấn đề):** Bối cảnh, vấn đề cần giải quyết, mục tiêu, phạm vi và phương pháp nghiên cứu.
- **Phần II — Cơ sở lý thuyết:** Các khái niệm nền về Quản lý sự cố, Observability và kiến trúc AI Agent.
- **Phần III — Giải pháp:** Mô hình Planner/Executor của LLexus, Plan dạng lưu đồ, cơ chế Human-in-the-loop và cách áp dụng cho các khâu xử lý sự cố.
- **Phần IV — Triển khai:** Kiến trúc cụ thể, các công cụ, case study minh họa chạy qua kiến trúc từ đầu đến cuối và bản demo mô phỏng.
- **Phần V — Đánh giá và kết luận:** Đánh giá kết quả, rủi ro ảo giác (hallucination), phân quyền, giới hạn, hướng mở rộng và kết luận.

---

# II. CƠ SỞ LÝ THUYẾT

## 2.1. Quản lý sự cố phần mềm (Incident Management)

**Là gì?**
- Sự cố (incident) là sự kiện khiến dịch vụ ngừng hoạt động hoặc suy giảm hiệu năng, được tạo và ghi nhận trong hệ thống quản lý sự cố. Quản lý sự cố là quá trình phát hiện, xử lý sự cố để khôi phục dịch vụ nhanh nhất có thể.
- Có hai loại sự cố: do con người báo (kỹ sư hoặc khách hàng) và do máy tạo ra (công cụ giám sát tự động tạo khi chỉ số vượt ngưỡng). Mỗi sự cố được gán mức độ nghiêm trọng (severity), tự động theo luật hoặc thủ công.

**Hoạt động như thế nào?**
- Quy trình gồm: phân loại (triage) → chẩn đoán (diagnosis) → khắc phục tạm (mitigation). Sau đó là phân tích sau sự cố (post-incident analysis), dựa trên nhật ký sự cố mà kỹ sư ghi chú trong lúc xử lý.
- Ưu tiên số một là khắc phục tạm để đưa hệ thống về trạng thái hoạt động bình thường. Việc tìm nguyên nhân gốc (Root Cause Analysis - RCA) là quá trình riêng, thường lâu hơn và dẫn tới các hành động sâu hơn như sửa lỗi hoặc thay đổi bản triển khai.
- Hiệu quả được đo bằng thời gian khắc phục sự cố (Mean Time To Mitigate - MTTM).

**Thành phần liên quan đến đề tài**

**Bảng 2.1. Thành phần quản lý sự cố liên quan đến đề tài**

| Thành phần | Nội dung |
|---|---|
| Sự cố và mức độ nghiêm trọng | Sự cố do máy tạo thường kèm sẵn thông tin và chỉ số vi phạm ngưỡng; loại sự cố tương quan chặt với TSG cần dùng |
| Kỹ sư trực | Kỹ sư độ tin cậy hệ thống (Site Reliability Engineer - SRE), người phụ trách ứng cứu (Designated Response Individual - DRI) hoặc kỹ sư trực (on-call engineer) — người thực hiện xử lý sự cố |
| Tài liệu hướng dẫn xử lý sự cố (Troubleshooting Guide - TSG) | Văn bản mô tả các bước điều tra, lệnh cần chạy và điểm rẽ nhánh tùy kết quả bước trước; còn gọi là runbook, playbook, quy trình thao tác (Method of Procedure - MOP); thường được viết khi một sự cố lặp lại nhiều lần |
| Nhật ký sự cố | Ghi lại hành động đã làm và kết quả, phục vụ phân tích sau sự cố hoặc bàn giao giữa các kỹ sư |
| MTTM | Thước đo thời gian khắc phục tạm; TSG tồn tại có tương quan mạnh với MTTM |

- TSG là thành phần trung tâm của đề tài nhưng thường dài, khó đọc và thay đổi thường xuyên (số liệu ở mục 1.1), khiến việc đọc và làm theo thủ công bị chậm.

## 2.2. Khả năng quan sát (Observability)

**Là gì?**
- Observability là khả năng hiểu trạng thái bên trong của hệ thống dựa trên dữ liệu mà nó phát ra [6]. Đây là khái niệm chuẩn ngành, không nằm trong bài báo LLexus.

**Hoạt động như thế nào?**
- Hệ thống liên tục phát ra dữ liệu, được thu thập và lưu trữ. Công cụ giám sát đặt ngưỡng trên các chỉ số để tự động tạo sự cố; khi có sự cố, kỹ sư truy vấn dữ liệu này để chẩn đoán và quyết định bước xử lý tiếp theo.

**Thành phần liên quan đến đề tài**

**Bảng 2.2. Thành phần Observability liên quan đến đề tài**

| Thành phần | Nội dung |
|---|---|
| Nhật ký (log) | Bản ghi sự kiện của hệ thống, truy xuất bằng công cụ lấy log |
| Chỉ số (metrics) | Số liệu đo theo thời gian như độ trễ, mức dùng CPU |
| Vết truy vấn (trace) | Dấu vết một yêu cầu đi qua các dịch vụ *(thành phần thứ ba của Observability chuẩn ngành; các ví dụ trong LLexus chủ yếu dùng log và metrics)* |
| Công cụ truy vấn | Kusto query, PowerShell, lệnh Azure, công cụ metrics ứng dụng/tài nguyên — là cách Agent lấy dữ liệu |

## 2.3. Kiến trúc AI Agent

**Là gì?**
- Mô hình ngôn ngữ lớn (Large Language Model - LLM) giỏi các tác vụ ngôn ngữ tự nhiên và ở mức nhất định có thể suy luận, lập kế hoạch đơn giản.
- AI Agent là hệ thống dùng LLM làm bộ não suy luận, không chỉ sinh văn bản như chatbot mà còn lập kế hoạch và hành động thông qua công cụ.

**Hoạt động như thế nào?**
- Agent nhận mục tiêu → lập kế hoạch các bước → gọi công cụ để lấy dữ liệu hoặc thực hiện hành động → nhận kết quả, lưu lại trạng thái → quyết định bước tiếp theo hoặc dừng. Kỹ thuật ReAct [4] xen kẽ suy luận và hành động trong vòng lặp này; đã được dùng cho bài toán RCA [2].
- Hạn chế: đầu ra của LLM biến thiên giữa các lần chạy và dễ ảo giác (hallucination), nên khó tin tưởng để tự động xử lý sự cố; chi phí gọi LLM cũng tăng theo số sự cố.

**Thành phần liên quan đến đề tài**

**Bảng 2.3. Thành phần AI Agent liên quan đến đề tài**

| Thành phần | Nội dung |
|---|---|
| LLM | Hiểu TSG, log và lập luận; trong LLexus dùng GPT-4-Turbo |
| Lập kế hoạch (Planning) | Chia nhiệm vụ thành các bước, ví dụ kỹ thuật chain-of-thought [3] |
| Gọi công cụ (Tool Calling) | Gọi chương trình bên ngoài thay vì để LLM tự "đoán"; LLexus chia hai loại: *script tool* (truy xuất dữ liệu hoặc thực hiện hành động, chạy xác định) và *semantic tool* (LLM đọc hiểu log, trích thông tin) |
| Bộ nhớ (Memory) | Lưu tham số và kết quả từng bước để dùng ở bước sau, cho phép tạm dừng/tiếp tục khi chờ sự kiện bên ngoài *(bài báo gọi là "state store"; gọi là Memory là cách diễn đạt của báo cáo này)* |
| Tự kiểm tra (validation/self-reflection) | Cho LLM rà soát lại đầu ra theo bộ tiêu chí để giảm ảo giác [5] |
| Con người giám sát (Human-in-the-loop) | Kỹ sư duyệt kết quả của LLM trước khi dùng; đây là cơ chế an toàn trọng tâm của đề tài |

# III. GIẢI PHÁP

## 3.1. Ý tưởng tổng quát: tách Planner và Executor

- Giải pháp tham khảo là LLexus [1]: thay vì để LLM đọc TSG rồi tự xử lý sự cố, dùng LLM ở pha **lập kế hoạch ngoại tuyến** để biến TSG thành một kế hoạch thực thi (Plan) chính xác, sau đó **thực thi trực tuyến** Plan đã được kỹ sư duyệt khi sự cố xảy ra.
- Hai thành phần chính:
  - **Planner (ngoại tuyến):** được kích hoạt khi TSG được tạo hoặc sửa; nhận TSG và danh sách công cụ có sẵn, sinh ra Plan và phản hồi để kỹ sư cải thiện TSG.
  - **Executor (trực tuyến):** được kích hoạt mỗi khi có sự cố mới; lấy Plan liên quan, đọc thông tin sự cố, chạy từng bước và ghi chú hành động, quyết định vào nhật ký sự cố.
  - Kèm theo là Plan Compiler và bước kiểm tra (validation) để bảo đảm Plan đầy đủ và thực thi được.
- So sánh với các hướng khác:

**Bảng 3.1. So sánh các hướng dùng LLM trong xử lý sự cố**

| Hướng | Cách làm | Hạn chế |
|---|---|---|
| Để LLM đọc TSG và tự xử lý lúc sự cố | LLM chạy TSG trực tiếp | Chất lượng TSG kém; đầu ra không ổn định, dễ ảo giác; chi phí gọi LLM lặp lại ở mỗi sự cố |
| Agent trực tuyến kiểu ReAct (thường dùng cho RCA) | LLM suy luận và chọn công cụ trước mỗi hành động | Đường điều tra không xác định; chi phí tăng theo ngữ cảnh khi điều tra kéo dài |
| Co-pilot/chat | LLM đề xuất từng bước, kỹ sư duyệt từng bước | Thời gian vẫn bị giới hạn bởi sự chú ý của con người |
| **LLexus** | LLM lập Plan một lần, Executor chạy xác định | Chỉ áp dụng cho sự cố đã biết, có TSG |

- Bốn lựa chọn thiết kế cốt lõi:
  - Sinh Plan lúc tạo/sửa TSG chứ không phải lúc xử lý sự cố — giảm chi phí LLM và rút ngắn thời gian khắc phục nhờ dùng Plan dựng sẵn.
  - Sinh Plan lặp theo từng bước (khung cấp cao trước, chi tiết từng bước sau) — Plan chi tiết hơn mà hạn chế ảo giác.
  - Kỹ sư duyệt Plan ngay khi TSG được viết — lỗi hoặc thiếu sót được sửa trước khi sự cố xảy ra.
  - Dùng công cụ cụ thể đã có (truy xuất log, khởi động lại máy...) thay vì công cụ tổng quát như SSH — giảm chi phí LLM, thu hẹp phạm vi ảo giác và không cấp quyền truy cập tự do vào hệ thống thật.

## 3.2. Plan dạng lưu đồ

- Plan là đồ thị có hướng theo kiểu lưu đồ BPMN (Business Process Model and Notation): mỗi nút là một bước, cạnh liền thể hiện luồng thực thi, cạnh đứt nét thể hiện luồng dữ liệu giữa các bước. Cho phép vòng lặp.
- Ba loại bước:
  - **Hành động (action):** gọi một công cụ với các tham số cần thiết; luôn có đúng một bước kế tiếp.
  - **Điều kiện (condition):** rẽ nhánh theo biểu thức (ví dụ CPU > 60%); có từ hai bước kế tiếp trở lên.
  - **Sự kiện (event):** chờ một hành động bên ngoài hoặc hẹn giờ rồi mới chạy tiếp.
- Mỗi bước hành động gọi một công cụ thuộc một trong hai loại đã nêu ở mục 2.3: script tool (chạy xác định, không cần LLM) hoặc semantic tool (dùng LLM để đọc hiểu).
- Plan Compiler kiểm tra các quy tắc như: mọi bước hành động đều có công cụ, mọi bước đều đến được, biểu thức điều kiện hợp lệ, đầu vào của mỗi bước lấy được từ bước trước/sự cố/giá trị định sẵn.
- Ví dụ rút gọn trong bài báo — TSG xử lý độ trễ cao của web server: xác định web server bị chậm → lấy độ trễ → nếu độ trễ vượt ngưỡng thì lấy mức dùng CPU → nếu CPU > 60% thì tăng số máy chủ, chờ một giờ rồi quay lại bước lấy độ trễ; nếu không thì ghi tóm tắt và chuyển cho kỹ sư; nếu độ trễ không vượt ngưỡng thì ghi tóm tắt hành động và đóng sự cố.

## 3.3. Cơ chế Human-in-the-loop

- Kỹ sư tham gia ở pha lập kế hoạch theo vòng lặp: Planner sinh Plan và phản hồi → kỹ sư xem Plan → sửa TSG → chạy lại Planner, cho tới khi Plan đạt yêu cầu.
- **TSG là nguồn chân lý (source of truth):** nếu Plan có vấn đề, kỹ sư sửa TSG rồi chạy lại Planner chứ không sửa trực tiếp Plan. Nhờ đó TSG được cải thiện dần cho cả người đọc lẫn tự động hóa.
- Duyệt một lần lúc viết TSG thay vì duyệt ở mỗi sự cố: con người không còn là điểm nghẽn khi xử lý sự cố, nhưng vẫn kiểm soát được những gì Executor sẽ làm.
- Khi Executor chạy, hầu như không cần giám sát; con người chỉ cần can thiệp với các tác vụ đòi hỏi hành động vật lý (như thay thiết bị) hoặc khi Plan chuyển sự cố cho kỹ sư (bước leo thang - escalate).
- Bằng chứng từ các case study của bài báo: TSG viết rõ ràng thì Plan tốt hơn; với một TSG chất lượng thấp, Plan ban đầu chỉ có 12 bước và thiếu nhiều nhánh, sau nhiều vòng sửa TSG thì Plan đầy đủ 21 bước; ở một TSG khác, sau khi bổ sung vài dòng hướng dẫn, Planner bỏ được bước "leo thang" sai.

## 3.4. Áp dụng cho các khâu xử lý sự cố

Chuỗi tác vụ trong phạm vi đề tài: nhận cảnh báo → thu thập log/metrics → phân tích và đề xuất hành động → lập báo cáo sự cố. Giải pháp Planner/Executor được áp dụng như sau:

**Bảng 3.2. Áp dụng giải pháp cho các khâu xử lý sự cố**

| Khâu | Cách giải pháp áp dụng | Mức bài báo hỗ trợ |
|---|---|---|
| Nhận cảnh báo/sự cố | Executor được kích hoạt khi có sự cố mới và lấy Plan tương ứng. Việc ánh xạ sự cố → TSG dựa vào ánh xạ có sẵn (bài báo không đề xuất cách ánh xạ mới) | Có, nhưng bài báo **không** làm lọc cảnh báo hay giảm quá tải cảnh báo; việc này là hướng mở rộng |
| Thu thập log/metrics | Các bước hành động gọi script tool (truy vấn log, Kusto, metrics, PowerShell); semantic tool đọc hiểu kết quả | Có (trong các case study) |
| Phân tích và đề xuất/thực hiện hành động | Các bước điều kiện rẽ nhánh theo ngưỡng; các bước hành động thực hiện khắc phục tạm (ví dụ tăng số máy chủ) hoặc leo thang cho kỹ sư | Có, nhưng ở mức *khắc phục tạm theo Plan đã duyệt*; **không** làm RCA |
| Lập báo cáo sự cố | Executor ghi các hành động và quyết định vào nhật ký sự cố, có bước tóm tắt hành động và đóng sự cố; phục vụ kiểm tra sau sự cố | Một phần: ghi nhật ký có; sinh báo cáo postmortem hoàn chỉnh **chưa** được bài báo chứng minh |

- Phần nằm ngoài những gì LLexus chứng minh (lọc cảnh báo, RCA, sinh postmortem) nên báo cáo chỉ nêu như hướng mở rộng, không coi là kết quả của bài báo.

# IV. TRIỂN KHAI

## 4.1. Kiến trúc tổng thể

- Kiến trúc logic tham khảo gồm hai luồng, lấy cảm hứng từ cách LLexus [1] hiện thực hóa (Hình 4.1):
  - *Ngoại tuyến:* khi TSG được tạo hoặc sửa, Planner biến TSG thành Plan. Plan qua Plan Compiler rồi được kỹ sư rà soát. Nếu chưa đạt, kỹ sư sửa TSG và chạy lại Planner; nếu đạt, Plan được duyệt và lưu lại.
  - *Trực tuyến:* khi có sự cố mới, Executor lấy Plan đã duyệt tương ứng và chạy từng bước. Executor gọi công cụ đã đăng ký để tác động lên hệ thống, lưu kết quả vào kho trạng thái và ghi nhật ký sự cố.

![Hình 4.1. Kiến trúc logic tham khảo: luồng ngoại tuyến (Planner) và trực tuyến (Executor)](images/kien-truc-4-1.png)

*Hình 4.1. Kiến trúc logic tham khảo gồm luồng ngoại tuyến (Planner) và luồng trực tuyến (Executor), lấy cảm hứng từ LLexus [1].*

**Các thành phần dùng LLM của Planner** (mỗi thành phần là một lời gọi LLM riêng):

**Bảng 4.1. Các thành phần dùng LLM của Planner**

| Thành phần | Vai trò |
|---|---|
| Tool Selection | Chọn trong danh sách công cụ những công cụ liên quan đến TSG (dùng chain-of-thought); mỗi công cụ cần có mô tả đủ chi tiết: tên, mục đích, tham số đầu vào (tên, mô tả, bắt buộc hay không), đầu ra |
| Plan Schema Extractor | Dựng khung Plan cấp cao: mô tả từng bước, loại bước, bước kế tiếp và biểu thức cho các bước điều kiện |
| Step Details Extractor | Với từng bước: chọn công cụ, xác định tham số đầu vào cùng nguồn của chúng, và đầu ra; nếu không có công cụ phù hợp thì đề xuất công cụ mới (kèm mô tả) |
| Validation | Sau mỗi thành phần trên, LLM tự rà soát đầu ra theo bộ mục tiêu (self-reflection); nếu không hợp lệ thì chạy lại thành phần đó kèm lý do và gợi ý sửa, lặp tới khi hợp lệ hoặc hết số lần thử; khi đó phản hồi được gửi cho người viết TSG |

- Sau các thành phần trên, Plan Compiler kiểm tra Plan bằng các quy tắc cố định, không gọi LLM (xem mục 3.2).
- Đầu ra của Planner là một đối tượng JSON mô tả các bước, quan hệ giữa chúng và chi tiết để thực thi từng bước.
- **Executor** có trạng thái (stateful): với mỗi bước, nó thu thập tham số từ kho trạng thái, gọi công cụ tương ứng rồi lưu kết quả lại cho các bước sau. Semantic tool được chạy bằng LLM với prompt riêng cho bước đó. Executor cũng xử lý phần hạ tầng và xác thực cần thiết, và có thể tạm dừng rồi chạy tiếp khi chờ sự kiện bên ngoài.
- **Công nghệ LLexus đã dùng** (có thể thay bằng nền tảng tương đương khi áp dụng kiến trúc logic này):

**Bảng 4.2. Công nghệ LLexus đã dùng**

| Thành phần | Công nghệ trong LLexus |
|---|---|
| Dịch vụ lõi | Azure Functions (Python), cung cấp REST API cho Planner và Executor |
| Planner | Ba Azure Functions chạy bất đồng bộ (khởi tạo, thực thi sinh Plan, lấy Plan), điều phối bằng Azure Queue và Azure Cosmos DB |
| Executor | Azure Durable Functions — hỗ trợ thực thi có trạng thái, xử lý sự kiện, tạm dừng/tiếp tục |
| Tích hợp LLM | Semantic Kernel; mô hình GPT-4-Turbo qua Azure OpenAI API |
| Công cụ | Kusto query, PowerShell, lệnh Azure, truy vấn log, script Python |

## 4.2. Các công cụ và luồng dữ liệu

- **Mô tả công cụ là điều kiện để Planner chọn đúng:** vì LLM đánh giá công cụ dựa trên ngữ nghĩa nên mỗi công cụ phải có tên dễ hiểu, mô tả mục đích, và danh sách tham số vào/ra chi tiết (thường lấy được từ tài liệu của công cụ).
- **Ví dụ các công cụ theo từng khâu** (trích từ ví dụ web server của bài báo):

**Bảng 4.3. Ví dụ công cụ theo từng khâu**

| Khâu | Công cụ ví dụ | Loại |
|---|---|---|
| Nhận sự cố | Xác định máy chủ bị ảnh hưởng từ mô tả và chỉ số của sự cố | Semantic tool |
| Thu thập log/metrics | Lấy độ trễ đầu-cuối; lấy mức dùng CPU | Script tool (truy xuất) |
| Hành động khắc phục | Tăng/giảm số máy chủ (Admin tool) | Script tool (hành động) |
| Ghi nhận/báo cáo | Tóm tắt hành động đã làm; đóng sự cố; leo thang (Incident tool) | Script tool |

- **Luồng dữ liệu:** tham số đầu vào của một bước có thể đến từ (1) kết quả của bước trước, (2) thông tin sự cố, hoặc (3) giá trị định sẵn trong TSG. Kết quả của mỗi bước được lưu vào kho trạng thái để bước sau dùng; trên lưu đồ, đây là các cạnh đứt nét. Plan Compiler bảo đảm mọi tham số bắt buộc đều có nguồn lấy được.
- **Nguyên tắc về công cụ:** chỉ dùng các công cụ cụ thể mà đội vận hành đã có; hành động nào chưa có công cụ thì Planner chỉ có thể đề xuất công cụ mới để kỹ sư bổ sung, hoặc giao cho LLM phân tích đầu ra của công cụ (việc vốn do kỹ sư làm).

## 4.3. Case study

### 4.3.1. Các case study trong bài báo LLexus

**Bảng 4.4. Các case study trong bài báo LLexus**

| Case study | Đặc điểm TSG | Kết quả |
|---|---|---|
| Service Fabric — nâng cấp runtime thất bại do BackupRestoreService (TSG công khai) | Viết rõ ràng, các bước tuần tự, lệnh PowerShell | Plan 5 bước sinh ra ngay lần đầu, không cần kỹ sư sửa TSG; chi phí sinh Plan $0,60 |
| Service Fabric — sao lưu định kỳ ngừng hoạt động (TSG công khai) | Có bước điều kiện và bước sự kiện (chờ 2 phút cho chính sách có hiệu lực) | Cần thêm một vòng lặp: kỹ sư bổ sung hướng dẫn cho trường hợp không có vấn đề, Planner bỏ bước leo thang sai; chi phí $1,71 theo Bảng 2 của bài báo |
| Hành vi bất thường ở liên kết mạng (TSG nội bộ Microsoft) | Chất lượng thấp, mô tả và thứ tự các bước không rõ | Plan đầu chỉ 12 bước, thiếu nhiều nhánh; sau nhiều vòng sửa TSG, Plan cuối có 21 bước đầy đủ |

### 4.3.2. Kịch bản minh họa: nghẽn Database Connection Pool

*(Đây là kịch bản giả định do báo cáo xây dựng để minh họa kiến trúc ở 4.1–4.2, không phải case study của bài báo và không có số liệu đo thực tế; kịch bản được chạy thử bằng bản demo mô phỏng ở mục 4.4.)*

**Sự cố:** công cụ giám sát tự động tạo sự cố khi dịch vụ thanh toán phản hồi chậm và báo lỗi hết thời gian chờ; chỉ số cho thấy pool kết nối tới cơ sở dữ liệu (DB) gần đạt mức tối đa.

**TSG (giả định):**
1. Xác định dịch vụ và DB bị ảnh hưởng từ mô tả sự cố.
2. Lấy số kết nối đang dùng và kích thước tối đa của pool.
3. Nếu mức dùng pool ≤ 90%: ghi nhận và chuyển kỹ sư (không phải nghẽn pool).
4. Nếu > 90%: lấy danh sách phiên giữ kết nối lâu.
5. Nếu có phiên ở trạng thái "idle in transaction" quá 5 phút: đóng các phiên đó. Nếu không: tăng kích thước pool tạm thời lên mức đã được duyệt.
6. Chờ 5 phút, lấy lại mức dùng pool. Nếu < 70%: ghi tóm tắt và đóng sự cố; ngược lại: leo thang cho kỹ sư DB.

**Plan sau khi kỹ sư rà soát và duyệt:**

**Bảng 4.5. Plan xử lý nghẽn Database Connection Pool**

| # | Bước | Loại | Công cụ |
|---|---|---|---|
| 1 | Xác định dịch vụ và DB từ sự cố | Hành động | Semantic tool |
| 2 | Lấy số kết nối đang dùng/tối đa | Hành động | Script tool (metrics) |
| 3 | Mức dùng pool > 90%? (Đúng → bước 4; Sai → bước 3b) | Điều kiện | — |
| 3b | Ghi nhận không phải nghẽn pool và chuyển kỹ sư DB | Hành động | Script tool (Incident) |
| 4 | Lấy danh sách phiên giữ kết nối lâu | Hành động | Script tool (truy vấn DB) |
| 5 | Có phiên "idle in transaction" > 5 phút? | Điều kiện | — |
| 6a | Đóng các phiên đó | Hành động | Script tool (hành động) |
| 6b | Tăng kích thước pool lên mức đã duyệt | Hành động | Script tool (admin) |
| 7 | Chờ 5 phút | Sự kiện (hẹn giờ) | — |
| 8 | Lấy lại số kết nối đang dùng | Hành động | Script tool (metrics) |
| 9 | Mức dùng pool < 70%? | Điều kiện | — |
| 10 | Tóm tắt hành động và đóng sự cố / tóm tắt và leo thang cho kỹ sư DB | Hành động | Script tool (Incident) |

**Chạy qua kiến trúc:**
- *Ngoại tuyến:* Planner sinh Plan từ TSG. Khi duyệt, kỹ sư nhận thấy bước 6a là hành động có tác động lớn nên sửa TSG để giới hạn phạm vi (chỉ phiên của tài khoản ứng dụng) và ghi rõ mức pool tối đa được phép ở 6b; Planner chạy lại — đúng vòng lặp "sửa TSG → chạy lại" ở mục 3.3.
- *Trực tuyến, đường chạy thuận lợi:* Executor lấy Plan → bước 1 trích ra dịch vụ thanh toán và DB → bước 2 cho thấy pool dùng 97% → bước 4 tìm thấy các phiên "idle in transaction" kéo dài → bước 6a đóng các phiên → bước 7 chờ 5 phút → bước 8–9 cho thấy pool còn 55% → đóng sự cố; nhật ký sự cố ghi đủ hành động và quyết định.
- *Đường rẽ nhánh:* nếu không có phiên treo, Executor đi qua 6b tăng pool tạm thời; nếu sau 5 phút pool vẫn > 70% thì leo thang cho kỹ sư DB kèm tóm tắt những gì đã làm.
- *Ngoài phạm vi:* Plan chỉ khắc phục tạm; việc tìm vì sao phiên bị treo (ví dụ mã nguồn không đóng giao dịch) là RCA, thuộc quy trình riêng sau sự cố.

## 4.4. Demo minh họa

*(Bản demo đơn giản hóa, viết lại từ mô tả của bài báo LLexus; không phải bản tái hiện hệ thống của Microsoft và không kết nối hệ thống thật. Mã nguồn và hướng dẫn chạy nằm trong thư mục `demo/`.)*

- **Mục đích:** cho thấy kiến trúc ở mục 4.1 chạy được trên kịch bản nghẽn Database Connection Pool ở mục 4.3.2, và quan sát các rủi ro (ảo giác, Plan sai) trong thực tế.
- **Công nghệ:** Python (thư viện chuẩn), mô hình Qwen2.5 7B chạy cục bộ qua Ollama (miễn phí, thay cho GPT-4-Turbo của bài báo), môi trường giả lập (pool kết nối, phiên DB, đồng hồ giả lập).
- **Giao diện web:** demo được bọc thành ứng dụng web (backend FastAPI, frontend React) chạy tại `localhost`, gồm hai màn. *Màn "Sự cố xảy ra"*: khi gây sự cố, chỉ số giả lập (mức dùng pool, độ trễ, tỉ lệ lỗi) xấu đi, cảnh báo nổ rồi Agent tự chạy Plan đã duyệt; lưu đồ sáng dần từng bước, chỉ số hồi phục, có nhật ký sự cố và nút chạy lại 10 lần để kiểm tra tính xác định; có thể bật chốt kỹ sư xác nhận bước rủi ro cao (đề xuất của báo cáo, mục 5.3). *Màn "Chuẩn bị"*: phát lại **bản ghi một lần chạy thật** của Planner (ghi sẵn, không phải sinh trực tiếp), kỹ sư rà soát và sửa Plan, chạy thử Plan trên 4 kịch bản so với yêu cầu của TSG, rồi duyệt; Plan đã duyệt là Plan dùng ở màn "Sự cố". Backend dùng lại nguyên mã Planner/Executor/Compiler của demo; chỉ số, cảnh báo và đồng hồ đều là giả lập.
- **Ánh xạ sang kiến trúc 4.1:**

**Bảng 4.6. Ánh xạ demo sang kiến trúc**

| Thành phần kiến trúc | Trong demo |
|---|---|
| Tool Selection → Plan Schema → Step Details | Planner gọi LLM theo ba giai đoạn; đầu ra ép theo JSON schema; tham số của từng bước chỉ được chọn trong các nguồn đúng kiểu |
| Validation (self-reflection) | LLM tự rà lại từng bước hành động và bước điều kiện so với TSG |
| Plan Compiler | Kiểm tra bằng quy tắc cố định: bước đến được, có đường kết thúc, đủ tham số đúng kiểu, dữ liệu lấy từ bước chắc chắn đã chạy trước |
| Human-in-the-loop | Planner in Plan ra cho kỹ sư và chỉ lưu `approved=true` khi được duyệt; Executor từ chối chạy Plan chưa duyệt |
| Executor | Chạy xác định, có kho trạng thái; LLM chỉ dùng ở một semantic tool (`identify_service`) |
| Công cụ | Danh mục đăng ký, mỗi công cụ có mức rủi ro (đọc / thấp / trung bình / cao); `terminate_sessions` chỉ đóng phiên idle-in-transaction của tài khoản ứng dụng |

- **Chạy Executor với Plan đã duyệt trên bốn kịch bản mô phỏng:**

**Bảng 4.7. Kết quả chạy Executor trên bốn kịch bản mô phỏng**

| Kịch bản | Đường đi của Executor | Kết quả |
|---|---|---|
| `idle` — 42 phiên treo, pool 97% | Đóng phiên → chờ 5 phút → pool 55% | Đóng sự cố |
| `no_idle` — không có phiên treo | Tăng pool lên 150 → chờ 5 phút → pool 64,7% | Đóng sự cố |
| `unresolved` — chỉ 5 phiên treo | Đóng phiên → chờ → pool vẫn 92% | Leo thang cho DBA |
| `healthy` — pool chỉ 40% | Không vượt 90% | Ghi nhận không phải nghẽn pool, chuyển kỹ sư |

![Hình 4.2. Màn "Sự cố xảy ra" của demo](images/demo-su-co-4-2.png)

*Hình 4.2. Màn "Sự cố xảy ra" sau khi Executor xử lý xong kịch bản `idle`: mức dùng pool giảm từ 97% còn 55%, lưu đồ tô sáng đường đã chạy (môi trường mô phỏng).*

- **Quan sát khi chạy:**
  - Executor chạy lại 10 lần cho cùng đường đi và kết quả (10/10), chỉ gọi LLM một lần ở semantic tool (khi bật LLM; nếu không, semantic tool dùng quy tắc dự phòng); nhật ký sự cố ghi đủ hành động.
  - Với TSG có bước chưa có công cụ (xóa cache Redis), Planner không tự bịa công cụ mà phản hồi cho người viết TSG.
  - Planner với mô hình 7B **không ổn định**: có lần không dựng được khung hợp lệ phải thử lại, có lần Plan qua được Plan Compiler nhưng vẫn sai ngữ nghĩa (bỏ nhánh "không phải nghẽn pool → leo thang" hoặc bỏ bước kiểm tra "có phiên treo?"), và bước tự kiểm tra bằng LLM của mô hình nhỏ không phát hiện được. Vì vậy Plan dùng cho Executor trong demo là Plan đã được kỹ sư đọc và duyệt.
  - Bản ghi một lần chạy thật của Planner cho ra Plan qua Plan Compiler nhưng **cả 4 kịch bản chạy thử đều lệch yêu cầu của TSG** (nhánh "không phải nghẽn pool" nối nhầm sang bước tăng pool, thiếu bước kiểm tra "có phiên treo?"). Sau khi kỹ sư sửa ba chỗ trên giao diện (đổi nhánh, thêm bước điều kiện, đổi bước kế tiếp), cả 4 kịch bản khớp TSG và Plan được duyệt. Lưu ý: việc sửa thẳng vào Plan là cách đơn giản hóa của demo để trình diễn nhanh; theo LLexus (mục 3.3), TSG mới là nguồn chân lý, nên khi áp dụng thật kỹ sư cần đưa các chỗ sửa này vào TSG rồi chạy lại Planner.
  - Khi chuẩn bị bản ghi còn phát hiện Planner chạy ở nhiệt độ 0 nên **xác định hoàn toàn**: bấm sinh lại hoặc thử lại bên trong Planner cho đúng kết quả cũ (đây là lý do một số lần sinh live lặp lại cùng một lỗi). Demo đã sửa để các lần thử lại dùng độ ngẫu nhiên nhẹ.

![Hình 4.3. Chạy thử Plan trước khi duyệt](images/demo-chay-thu-4-3.png)

*Hình 4.3. Chạy thử Plan do Planner sinh (bản ghi sẵn) trước khi kỹ sư sửa: cả 4 kịch bản lệch yêu cầu của TSG dù Plan đã qua Plan Compiler.*

# V. ĐÁNH GIÁ VÀ KẾT LUẬN

## 5.1. Đánh giá

**Kết quả từ bài báo**
- *Chất lượng Plan phụ thuộc chất lượng TSG:* TSG càng rõ ràng thì Plan càng tốt; các tình huống mơ hồ hoặc phải suy ra từ ngữ cảnh làm Plan lệch. Quá trình lặp còn giúp cải thiện chính TSG.
- *Tính ổn định:* với một TSG đã cập nhật, bài báo sinh 10 Plan và cả 10 đều có cùng cấu trúc (lời mô tả từng bước có thể khác nhau). Tuy nhiên khi sinh lại Plan, một số bước từng bị đổi thứ tự vì TSG không nêu rõ thứ tự.
- *Chi phí sinh Plan:* $0,60 và $1,71 cho hai TSG công khai (mô hình GPT-4-Turbo); phần lớn chi phí (khoảng 85% ở case study đầu) nằm ở trích chi tiết từng bước và kiểm tra. Chi phí tăng theo số bước của TSG và số lần kiểm tra thất bại.
- *So với xử lý trực tuyến hoàn toàn:* theo giả định của bài báo (mỗi TSG ≈ $1,15 để sinh Plan; xử lý khoảng 500KB dữ liệu mỗi sự cố ≈ $0,5), LLexus rẻ hơn và hòa vốn chỉ sau rất ít sự cố; càng nhiều sự cố càng có lợi. Việc thực thi xác định còn nhanh hơn và ít rủi ro sai sót hơn.
- *Chưa có:* bài báo chưa đo được mức giảm MTTM hay giờ trực của kỹ sư; đây là mục tiêu đánh giá dài hạn của họ.

**Đánh giá kịch bản nghẽn Database Connection Pool** (nhận xét định tính của báo cáo)

**Bảng 5.1. Đánh giá kịch bản nghẽn Database Connection Pool**

| Tiêu chí | Nhận xét |
|---|---|
| Tính khả thi | Cao, vì sự cố đã biết, các bước điều tra rõ ràng và có sẵn công cụ cần thiết (metrics, truy vấn DB, admin) |
| Hiệu quả kỳ vọng | Executor chạy ngay khi có sự cố, không phải đọc TSG giữa lúc áp lực; mức giảm MTTM thực tế **chưa được đo** |
| Rủi ro chính | Bước 6a có thể đóng nhầm phiên; Plan thiếu nhánh nếu TSG không nêu các trường hợp khác |
| Điều kiện cần | TSG rõ ràng, công cụ được mô tả đầy đủ, Plan được kỹ sư duyệt kỹ |

## 5.2. Rủi ro ảo giác

**Bảng 5.2. Rủi ro ảo giác và biện pháp**

| Rủi ro | Biện pháp trong kiến trúc | Rủi ro còn lại |
|---|---|---|
| Plan sai/thiếu: bỏ nhánh, tự thêm bước (ví dụ bước leo thang không có trong ý đồ), đảo thứ tự bước | Sinh Plan lặp theo từng bước; Validation tự phản tư; Plan Compiler kiểm tra bằng quy tắc cố định; kỹ sư duyệt Plan | Kiểm tra bằng LLM chưa chắc tổng quát hóa (bài báo coi là câu hỏi mở) |
| Công cụ "bịa" hoặc dùng sai tham số | Chọn công cụ từ danh sách đã đăng ký, kiểm tra nguồn của tham số; công cụ thiếu chỉ được *đề xuất* để người bổ sung | Mô tả công cụ kém thì LLM chọn sai |
| Đường điều tra không xác định khi sự cố xảy ra | Thực thi Plan xác định; LLM chỉ dùng trong phạm vi một bước | Semantic tool vẫn có thể hiểu sai log trong bước đó |
| TSG mơ hồ làm Plan thay đổi giữa các lần sinh | TSG là nguồn chân lý; sửa TSG và chạy lại Planner | Cần kỹ sư duy trì TSG rõ ràng, dễ đọc |

- **Quan sát từ demo (mục 4.4):** với mô hình nhỏ (7B), Plan có thể qua Plan Compiler nhưng vẫn sai nhánh hoặc thiếu bước, và LLM tự kiểm tra không bắt được lỗi đó. Quy tắc cố định bắt được lỗi cấu trúc và dữ liệu, còn lỗi ngữ nghĩa vẫn cần kỹ sư duyệt Plan — cơ chế Human-in-the-loop là bắt buộc.

## 5.3. Phân quyền

*(Bài báo chỉ nêu việc tránh công cụ tổng quát như SSH và việc Executor xử lý xác thực; các nguyên tắc còn lại dưới đây là đề xuất của báo cáo, dựa trên nguyên tắc đặc quyền tối thiểu chuẩn ngành.)*

- **Chỉ gọi công cụ đã đăng ký:** Agent không có quyền truy cập tự do vào hệ thống; mọi tác động đi qua công cụ cụ thể có trong Plan đã duyệt.
- **Phân loại công cụ theo mức rủi ro:** chỉ đọc (truy xuất) → hành động có thể hoàn tác (tăng pool tạm thời) → hành động có tác động lớn (đóng phiên, khởi động lại). Mỗi loại được cấp quyền tương ứng.
- **Hành động rủi ro cao cần người xác nhận:** có thể đặt trước bằng bước sự kiện *tác vụ bên ngoài* (external action) — Plan tạm dừng cho tới khi kỹ sư xác nhận rồi mới chạy tiếp.
- **Thông tin xác thực nằm ở Executor**, không đưa vào prompt của LLM.
- **Nhật ký kiểm toán:** mọi hành động và quyết định đều được ghi vào nhật ký sự cố để kiểm tra sau.

## 5.4. Giới hạn và hướng mở rộng

**Giới hạn**
- Bài báo mới đánh giá sơ bộ qua ba case study, chưa chứng minh mức giảm MTTM.
- Chỉ xử lý sự cố đã biết và có TSG; tập trung *khắc phục tạm*, không làm RCA.
- Hiệu quả phụ thuộc chất lượng TSG; chi phí sinh Plan tăng theo độ dài/độ phức tạp của TSG.
- Executor cần thêm công sức để chạy được trong nhiều môi trường (tại chỗ và đám mây, nhiều mức xác thực).
- Phạm vi báo cáo: nghiên cứu học thuật; kịch bản DB Connection Pool là giả định và demo chỉ chạy trên môi trường giả lập với mô hình nhỏ (Qwen2.5 7B), nên không có số liệu đo MTTM thực tế và không triển khai hệ thống thật.

**Hướng mở rộng**
- Dùng mô hình ngôn ngữ nhỏ (Small Language Model - SLM) để chạy nhanh và rẻ hơn (bài báo đề cập).
- Học cách ánh xạ sự cố do khách hàng báo sang TSG phù hợp từ các sự cố đã xử lý (bài báo đề cập).
- Dùng sớm hơn trong vòng đời sự cố, khi chỉ số đang xấu đi nhưng chưa vượt ngưỡng (bài báo đề cập).
- Ngoài bài báo, đề tài có thể xem xét thêm: lọc cảnh báo, agent trực tuyến hỗ trợ RCA cho sự cố chưa biết, sinh báo cáo postmortem — các hướng này chưa được LLexus chứng minh.

## 5.5. Kết luận

- **Vấn đề:** TSG dài, khó đọc, thay đổi liên tục và chất lượng không đồng đều khiến việc khắc phục sự cố chậm; để LLM tự xử lý thì gặp ảo giác, kết quả không ổn định và chi phí tăng theo số sự cố.
- **Giải pháp:** tách Planner (ngoại tuyến, có Human-in-the-loop) và Executor (trực tuyến, xác định); dùng LLM một lần để biến TSG thành Plan dạng lưu đồ đã được kỹ sư duyệt.
- **Triển khai:** kiến trúc gồm các thành phần sinh Plan có kiểm tra ở từng bước và Executor có trạng thái, gọi công cụ cụ thể; được minh họa bằng các case study của bài báo, kịch bản nghẽn Database Connection Pool và bản demo mô phỏng.
- **Đánh giá:** hướng tiếp cận khả thi và tiết kiệm chi phí khi số sự cố tăng, nhưng phụ thuộc chất lượng TSG, vẫn còn rủi ro ảo giác cần kiểm soát bằng kiểm tra và con người duyệt; bằng chứng định lượng về MTTM còn thiếu.

---

**Tài liệu tham khảo**

[1] P. Las-Casas, A. G. Kumbhare, R. Fonseca, and S. Agarwal, "LLexus: an AI agent system for incident management," ACM SIGOPS Operating Systems Review, vol. 58, no. 1, pp. 23–36, 2024, doi: 10.1145/3689051.3689056.

*Các nguồn [2]–[5] được trích gián tiếp qua danh mục tài liệu của [1]:*

[2] D. Roy, X. Zhang, R. Bhave, C. Bansal, P. Las-Casas, R. Fonseca, and S. Rajmohan, "Exploring LLM-based agents for root cause analysis," FSE 2024.

[3] J. Wei et al., "Chain of thought prompting elicits reasoning in large language models," CoRR abs/2201.11903, 2022.

[4] S. Yao et al., "ReAct: Synergizing reasoning and acting in language models," ICLR 2023.

[5] N. Shinn et al., "Reflexion: Language agents with verbal reinforcement learning," arXiv:2303.11366, 2023.

[6] C. Majors, L. Fong-Jones, and G. Miranda, Observability Engineering. O'Reilly Media, 2022.
