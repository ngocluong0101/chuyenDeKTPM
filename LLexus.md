# Thuyết trình: LLexus — AI Agent trong Quản lý Sự cố Phần mềm

> Tài liệu hỗ trợ thuyết trình cho bộ slide `slides/index.html` (10 slide). Dùng song song: mở slide trên máy, đọc phần lời thuyết trình tương ứng bên dưới.

---

## I. Thông tin về tài liệu gốc

| Mục | Nội dung |
|---|---|
| **Tên bài báo** | *LLexus: an AI agent system for incident management* |
| **Tác giả** | Pedro Las-Casas, Alok Gautum Kumbhare, Rodrigo Fonseca, Sharad Agarwal |
| **Đơn vị công bố** | Microsoft |
| **Năm** | 2024 (dựa trên các trích dẫn nội bộ bài báo, gồm nhiều tài liệu tham khảo công bố năm 2024, và chú thích "Checked on May 5, 2024") |
| **Số trang trong file** | 14 trang (đánh số liên tục 23–36 — cho thấy đây là một bài trích từ kỷ yếu hội thảo/tuyển tập khoa học, định dạng 2 cột kiểu ACM) |
| **Lưu ý về venue** | File PDF không ghi rõ tên hội thảo/tạp chí cụ thể ở phần trích xuất được; nếu cần trích dẫn chuẩn APA/IEEE đầy đủ, nên kiểm tra lại trang bìa gốc hoặc tra trên Google Scholar/arXiv bằng tên bài báo. |

### Tóm tắt nội dung bài báo

Bài báo giới thiệu **LLexus**, một hệ thống AI Agent dựa trên LLM (GPT-4 Turbo) nhằm **tự động hóa việc thực thi Troubleshooting Guide (TSG)** — tài liệu hướng dẫn xử lý sự cố mà các kỹ sư on-call vẫn dùng thủ công. Thay vì để LLM đọc và hành động trực tiếp trên TSG tại thời điểm xảy ra sự cố (dễ tốn kém và "ảo giác"), nhóm tác giả đề xuất kiến trúc **hai giai đoạn tách biệt**:

1. **Planner** (ngoại tuyến — offline): dùng LLM để chuyển TSG thành một **Plan** dạng lưu đồ (flowchart) chính xác, có kỹ sư duyệt lại (Human-in-the-loop) qua nhiều vòng.
2. **Executor** (trực tuyến — online): khi có sự cố thật, chạy đúng theo Plan đã duyệt — xác định (deterministic), hầu như không cần gọi LLM.

Bài báo trình bày kiến trúc chi tiết (Tool Selection → Plan Schema Extractor → Step Details Extractor → Validation), minh họa qua 3 case study thực tế trên Azure Service Fabric và một dịch vụ nội bộ Microsoft, kèm phân tích chi phí cho thấy LLexus rẻ hơn đáng kể so với cách tiếp cận xử lý trực tuyến hoàn toàn khi số lượng sự cố tăng.

**Cấu trúc bài báo gốc:** Abstract → 1. Introduction → 2. Background: TSGs and Incident Management → 3. Overview of LLexus (Planner, Executor) → 4. Multi-step Plan Generation (Tool Selection, Plan Schema Extractor, Step Details Extractor, Validation) → 5. Implementation → 6. Evaluation (3 case study + Cost Analysis + Learnings) → 7. Related Work → 8. Conclusion → References.

---

## II. Lời thuyết trình theo từng slide

> Mẹo trình bày: nói tự nhiên theo ý, không học thuộc lòng từng chữ. Mỗi slide ước lượng 45–70 giây nói, tổng bài khoảng 8–10 phút.

### Slide 1 — Bìa (LLexus)

> "Em xin chào thầy/cô và các bạn. Hôm nay em sẽ trình bày và phân tích một bài báo nghiên cứu của Microsoft, công bố năm 2024, có tên là *LLexus: an AI agent system for incident management* — tạm dịch là 'LLexus: một hệ thống AI Agent cho quản lý sự cố'. Bài báo này nằm trong lĩnh vực mà đề tài chuyên đề của em đang nghiên cứu: ứng dụng AI Agent vào quản lý và xử lý sự cố phần mềm. Nhóm tác giả là Pedro Las-Casas, Alok Kumbhare, Rodrigo Fonseca và Sharad Agarwal, đều thuộc Microsoft."

### Slide 2 — Vấn đề: TSG quá tải

> "Đầu tiên cần hiểu vấn đề mà bài báo đang giải quyết. Ví dụ tại các công ty vận hành hệ thống lớn như Microsoft, khi xảy ra sự cố, kỹ sư trực (on-call engineer) sẽ dựa vào các tài liệu hướng dẫn xử lý sự cố, gọi là Troubleshooting Guide, viết tắt TSG. Nhưng chỉ riêng Microsoft đã có hơn 50.000 TSG, phục vụ hơn 60.000 kỹ sư. Vấn đề là chất lượng các tài liệu này rất không đồng đều — độ dài trung vị một TSG là 815 từ, có TSG dài tới 5.500 từ, để hiểu một TSG trung bình cần trình độ học vấn tương đương khoảng 20 năm đi học. Hệ quả là kỹ sư mất rất nhiều thời gian tra cứu, gây quá tải cảnh báo, còn thời gian khắc phục sự cố — MTTM — thì bị kéo dài. (Mean Time To Mitigate)"

### Slide 3 — Vì sao LLM tự đọc TSG trực tiếp thất bại

> "Thứ nhất, bản thân TSG chất lượng không đồng đều — ngôn ngữ mơ hồ, thiếu bước, input/output không nhất quán — nên ngay cả một kỹ sư giỏi đọc cũng khó làm theo, huống gì là AI. Thứ hai, đầu ra của LLM không ổn định, dễ xảy ra hiện tượng 'ảo giác' — tức là tự bịa ra thông tin hoặc hành động sai — mà nếu để nó tự hành động trực tiếp trên hệ thống thật thì rất rủi ro. Thứ ba, nếu mỗi lần có sự cố đều phải cho LLM đọc lại toàn bộ TSG, chi phí gọi mô hình sẽ tăng theo số lượng sự cố. Từ đó, nhóm tác giả đưa ra hướng giải quyết cốt lõi của LLexus: tách việc lập kế hoạch — chỉ làm một lần, có người duyệt — ra khỏi việc thực thi — làm nhiều lần, không cần LLM nữa."

### Slide 4 — Kiến trúc LLexus: Planner & Executor

> "Đây là kiến trúc tổng thể của LLexus, gồm hai thành phần chính. Thứ nhất là Planner, chạy ngoại tuyến — tức là chạy ngay khi TSG được viết mới hoặc chỉnh sửa, không liên quan gì tới sự cố thật. Planner dùng LLM để đọc TSG và biến nó thành một Plan — một kế hoạch thực thi dạng lưu đồ, có kỹ sư duyệt lại trước khi đưa vào sử dụng. Thứ hai là Executor, chạy trực tuyến — nghĩa là chỉ kích hoạt khi có sự cố thật xảy ra. Nó lấy đúng Plan đã được duyệt sẵn và chạy theo từng bước, gần như không cần gọi LLM nữa. Cách tách này giúp phần tốn kém và rủi ro — là dùng LLM để hiểu TSG — chỉ xảy ra một lần có kiểm soát, còn phần lặp lại nhiều lần thì nhanh, rẻ và ổn định."

### Slide 5 — Planner: 4 bước sinh Plan

> "Quá trình sinh Plan gồm 4 bước. Đầu tiên là Tool Selection — Planner chọn ra những công cụ phù hợp, có thể là script hoặc công cụ ngữ nghĩa, từ danh sách công cụ hệ thống đang có. Tiếp theo là Plan Schema Extractor — dựng khung của Plan dưới dạng lưu đồ, xác định các bước và luồng thực thi. Bước ba là Step Details Extractor — trích xuất chi tiết: mỗi bước cần tool nào, input gì, output gì. Cuối cùng là Validation — tự động kiểm tra tính đầy đủ và khả thi sau mỗi bước, nếu phát hiện lỗi thì phản hồi để tạo lại. Và quan trọng nhất: sau mỗi vòng, kỹ sư — tức con người — sẽ xem lại Plan được sinh ra, có thể chỉnh sửa lại TSG gốc để cải thiện, rồi lặp lại quá trình này cho đến khi đạt yêu cầu."

### Slide 6 — Cấu trúc Plan: Action / Condition / Event

> "Một Plan gồm ba loại bước, đây là một ví dụ minh họa: tình huống server web bị chậm (latency cao). -- Action step — thực thi một công cụ, ví dụ lấy chỉ số latency qua App Metrics. Condition step — hình thoi màu vàng, đánh giá một điều kiện để rẽ nhánh, ví dụ kiểm tra latency có vượt ngưỡng 60% hay không. Nếu đúng thì rẽ sang nhánh Action khác — dùng Admin Tool để scale up server. Nếu sai thì rẽ sang Event step — bước chờ, ví dụ chờ một giờ rồi mới kiểm tra lại. Cấu trúc ba loại bước này cho phép Plan mô tả được cả những tình huống phức tạp, có rẽ nhánh và có chờ đợi."

### Slide 7 — Executor: thực thi xác định, có trạng thái

> "Khi sự cố thật xảy ra, Executor sẽ đảm nhiệm việc thực thi. Có ba đặc điểm quan trọng. Một, nó chạy tuần tự theo đúng Plan đã được xác thực từ trước, hạn chế tối đa việc tự ý quyết định ngoài kế hoạch. Hai, nó có trạng thái — stateful — nhờ sử dụng Azure Durable Functions, nên có thể tạm dừng rồi tiếp tục, ví dụ khi phải chờ một hành động thủ công hoặc chờ một sự kiện bên ngoài. Ba, LLM chỉ được dùng trong phạm vi một bước đơn lẻ, không xuyên suốt toàn bộ quy trình — điều này giữ cho hệ thống vẫn xác định được và giảm chi phí. Bên phải là bảng so sánh hai loại công cụ: Script tools dùng cho những việc đã biết rõ, chạy trực tiếp không cần LLM, ví dụ lấy metric hay reboot server; còn Semantic tools dùng khi cần diễn giải thông tin mơ hồ, ví dụ đọc log, thì mới cần gọi LLM riêng cho bước đó."

### Slide 8 — 3 Case Study thực tế

> "Nhóm tác giả đã thử nghiệm LLexus qua ba case study thực tế. Case đầu tiên — Fabric Upgrade Fails trên Azure Service Fabric — vì TSG công khai này được viết rất rõ ràng, Plan 5 bước được sinh đúng ngay trong một lần, không cần chỉnh sửa gì thêm. Case thứ hai — Backup Policy Stops — phức tạp hơn vì có cả bước điều kiện và bước chờ, nên cần một vòng Human-in-the-loop để hoàn thiện TSG, và Plan cuối cùng tăng từ 12 lên 21 bước để bao phủ đầy đủ các tình huống. Case thứ ba — Unexpected Behavior in Network Link — dùng một TSG nội bộ chất lượng khá thấp, qua đó minh họa rõ vai trò của Semantic tool khi cần phân tích log và metric mơ hồ. Bài học chung rút ra là: chất lượng của TSG quyết định trực tiếp chất lượng của Plan sinh ra — và LLexus biến việc cải thiện TSG thành một vòng lặp liên tục giữa con người và AI, chứ không chỉ đơn thuần là một công cụ tự động hóa một chiều."

### Slide 9 — Phân tích chi phí

> "Một điểm mạnh khác của LLexus là bài toán chi phí. Bảng bên trái cho thấy chi phí sinh một Plan cho case Fabric Upgrade — tổng cộng chỉ khoảng 0,6 đô la, chủ yếu đến từ bước trích xuất chi tiết và kiểm tra tính hợp lệ. Vì Plan chỉ cần sinh một lần, trong khi nếu dùng cách tiếp cận xử lý trực tuyến hoàn toàn — tức là để LLM đọc lại TSG mỗi khi có sự cố — thì chi phí sẽ tăng tuyến tính theo số lượng sự cố. Bảng bên phải là một ước tính minh họa dựa trên giả định chi phí mà bài báo đưa ra: LLexus gần như hòa vốn ngay từ sự cố đầu tiên, và càng có nhiều sự cố xảy ra thì khoảng cách chi phí giữa hai cách tiếp cận càng nới rộng — ở mức 15 sự cố, LLexus chỉ tốn khoảng 8,65 đô la trong khi cách tiếp cận trực tuyến tốn gần 25 đô la."

### Slide 10 — Kết luận & hướng phát triển

> "Tóm lại, qua bài báo này, có thể rút ra thông điệp chính: AI Agent hoàn toàn có thể biến một tài liệu hướng dẫn xử lý sự cố thành hành động thực thi tự động, nhưng con người vẫn cần giữ quyền quyết định cuối cùng, thông qua cơ chế Human-in-the-loop. Ba điểm chính em muốn nhấn mạnh: một, LLexus giảm được thời gian khắc phục sự cố và chi phí vận hành nhờ tách lập kế hoạch có người duyệt ra khỏi thực thi tự động; hai, chất lượng TSG quyết định chất lượng Plan, và bản thân AI Agent cũng trở thành công cụ giúp cải thiện tài liệu vận hành; ba, hướng phát triển tiếp theo mà nhóm tác giả đề xuất là dùng các mô hình ngôn ngữ nhỏ hơn — Small Language Models — để giảm chi phí hơn nữa, mở rộng sang các sự cố do khách hàng báo cáo, và tự động hóa sớm hơn ngay trong vòng đời của sự cố. Em xin hết phần trình bày, cảm ơn thầy/cô và các bạn đã lắng nghe."

---

## III. Gợi ý câu hỏi phản biện có thể gặp (và hướng trả lời)

- **"LLexus có phải AI Agent thật sự không, hay chỉ là sinh kịch bản một lần?"** → Đúng là có một nghịch lý thú vị: phần "agentic" (suy luận, lập kế hoạch) chỉ diễn ra ở Planner (offline); lúc thực thi thật (online), hệ thống cố tình hoạt động xác định, gần như không còn tính agentic nữa — đây là lựa chọn kiến trúc có chủ đích để cân bằng giữa tính tự chủ và độ an toàn/chi phí, chứ không phải hạn chế về mặt công nghệ.
- **"Nếu TSG thay đổi liên tục thì sao?"** → Mỗi khi TSG được cập nhật, Planner sẽ chạy lại để sinh Plan mới; bài báo cũng nêu đây là một trong các lý do chính khiến nhóm phát triển chọn tiếp cận này thay vì viết code tự động hóa thủ công (vì TSG đổi quá thường xuyên).
- **"Giới hạn của nghiên cứu là gì?"** → Bài báo tự nhận còn ở giai đoạn đầu, chưa có đánh giá toàn diện trên quy mô lớn (số liệu MTTM thực tế), hiện chỉ tập trung vào sự cố do máy phát hiện (machine-generated incidents), và vẫn cần TSG viết tốt mới phát huy hiệu quả.
