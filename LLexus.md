# Thuyết trình: AI Agent trong Quản lý và Xử lý sự cố phần mềm

> Tài liệu hỗ trợ thuyết trình cho bộ slide `slides/index.html` (13 slide). Dùng song song: mở slide trên máy, đọc phần lời thuyết trình tương ứng bên dưới.

---

## I. Thông tin về tài liệu gốc

| Mục | Nội dung |
|---|---|
| **Tên bài báo** | *LLexus: an AI agent system for incident management* |
| **Tác giả** | Pedro Las-Casas, Alok Gautum Kumbhare, Rodrigo Fonseca, Sharad Agarwal |
| **Đơn vị công bố** | Microsoft |
| **Năm** | 2024 (dựa trên các trích dẫn nội bộ bài báo, gồm nhiều tài liệu tham khảo công bố năm 2024, và chú thích "Checked on May 5, 2024") |
| **Số trang trong file** | 14 trang (đánh số 23–36, định dạng 2 cột kiểu ACM) |
| **Nơi công bố** | ACM SIGOPS Operating Systems Review, tập 58, số 1, trang 23–36, 2024, doi: 10.1145/3689051.3689056 (tra trên web; file PDF không ghi). |

### Tóm tắt nội dung bài báo

Bài báo giới thiệu **LLexus**, một hệ thống AI Agent dựa trên LLM (GPT-4 Turbo) nhằm **tự động hóa việc thực thi Troubleshooting Guide (TSG)** — tài liệu hướng dẫn xử lý sự cố mà các kỹ sư on-call vẫn dùng thủ công. Thay vì để LLM đọc và hành động trực tiếp trên TSG tại thời điểm xảy ra sự cố (dễ tốn kém và "ảo giác"), nhóm tác giả đề xuất kiến trúc **hai giai đoạn tách biệt**:

1. **Planner** (ngoại tuyến — offline): dùng LLM để chuyển TSG thành một **Plan** dạng lưu đồ (flowchart) chính xác, có kỹ sư duyệt lại (Human-in-the-loop) qua nhiều vòng.
2. **Executor** (trực tuyến — online): khi có sự cố thật, chạy đúng theo Plan đã duyệt — xác định (deterministic), hầu như không cần gọi LLM.

Bài báo trình bày kiến trúc chi tiết (Tool Selection → Plan Schema Extractor → Step Details Extractor → Validation), minh họa qua 3 case study thực tế trên Azure Service Fabric và một dịch vụ nội bộ Microsoft, kèm phân tích chi phí cho thấy LLexus rẻ hơn đáng kể so với cách tiếp cận xử lý trực tuyến hoàn toàn khi số lượng sự cố tăng.

**Cấu trúc bài báo gốc:** Abstract → 1. Introduction → 2. Background: TSGs and Incident Management → 3. Overview of LLexus (Planner, Executor) → 4. Multi-step Plan Generation (Tool Selection, Plan Schema Extractor, Step Details Extractor, Validation) → 5. Implementation → 6. Evaluation (3 case study + Cost Analysis + Learnings) → 7. Related Work → 8. Conclusion → References.

---

## II. Lời thuyết trình theo từng slide

> Mẹo trình bày: nói tự nhiên theo ý, không học thuộc lòng từng chữ. Mỗi slide ước lượng 45–70 giây nói, tổng bài khoảng 12–15 phút, chưa tính thời gian chạy demo trực tiếp (chạy demo sau slide 11).

### Slide 1 — Bìa

> "Em xin chào thầy/cô và các bạn. Đề tài của em là *Nghiên cứu ứng dụng AI Agent trong quản lý và xử lý sự cố phần mềm*. Phần giải pháp em tham khảo chủ yếu bài báo *LLexus: an AI agent system for incident management* của nhóm tác giả tại Microsoft, công bố năm 2024."

### Slide 2 — Quản lý sự cố phần mềm là gì

> "Trước hết em nói về bài toán nền. Sự cố là sự kiện khiến dịch vụ ngừng hoạt động hoặc chạy chậm đi, và quản lý sự cố là phát hiện, xử lý để khôi phục dịch vụ nhanh nhất có thể. Quy trình gồm năm bước: phát hiện, phân loại, chẩn đoán, khắc phục tạm và rút kinh nghiệm. Ưu tiên số một là khắc phục tạm để người dùng dùng lại được. Thước đo quen dùng là MTTM, thời gian trung bình để khắc phục tạm một sự cố."

### Slide 3 — Xử lý sự cố thủ công đang chậm ở đâu

> "Vấn đề là các bước này đang phụ thuộc nhiều vào con người. Kỹ sư trực phải đọc tài liệu hướng dẫn xử lý sự cố, gọi là Troubleshooting Guide hay TSG, tra log, xem chỉ số rồi tự quyết định, ngay trong lúc dịch vụ đang gián đoạn. Tài liệu thì thường dài, mơ hồ, có chỗ lỗi thời; lại thay đổi liên tục nên khó viết code tự động cho từng tài liệu. Dẫn chứng từ khảo sát tại Microsoft: hơn 50.000 TSG cho hơn 60.000 kỹ sư (con số này bài báo trích từ nghiên cứu của Shetty và cộng sự); với 54 TSG của một nhóm, độ dài trung vị là 815 từ, dài nhất trên 5.500 từ; có TSG cần trình độ tương đương khoảng 20 năm học vấn; và trung vị khoảng 19 ngày giữa hai lần cập nhật, tính trên 54 TSG đó."

### Slide 4 — Vì sao để LLM tự đọc TSG trực tiếp không đáng tin cậy

> "Thứ nhất, bản thân TSG chất lượng không đồng đều — ngôn ngữ mơ hồ, thiếu bước, input/output không nhất quán — nên ngay cả một kỹ sư giỏi nhưng chưa quen dịch vụ đọc cũng khó làm theo, huống gì là AI. Thứ hai, đầu ra của LLM không ổn định, dễ xảy ra hiện tượng 'ảo giác' — tức là tự bịa ra thông tin hoặc hành động sai — mà nếu để nó tự hành động trực tiếp trên hệ thống thật thì rất rủi ro. Thứ ba, nếu mỗi lần có sự cố đều phải cho LLM đọc lại toàn bộ TSG, chi phí gọi mô hình sẽ tăng theo số lượng sự cố. Vì vậy đề tài chọn hướng tiếp cận tham khảo mô hình LLexus: tách việc lập kế hoạch — chỉ làm một lần, có người duyệt — ra khỏi việc thực thi — làm nhiều lần, chạy xác định, LLM chỉ được dùng bên trong từng bước riêng lẻ."

### Slide 5 — AI Agent là gì

> "Sang cơ sở lý thuyết. AI Agent là hệ thống dùng mô hình ngôn ngữ lớn làm bộ não suy luận, không chỉ trả lời bằng chữ mà còn lập kế hoạch và hành động. Nó hoạt động theo bốn ý: nhận mục tiêu, lập kế hoạch các bước, hành động, rồi ghi nhớ kết quả để quyết định bước tiếp theo hoặc dừng. Khác chatbot ở chỗ chatbot chỉ trả lời, người dùng phải tự làm; còn Agent tự thực hiện. Hạn chế là kết quả có thể khác nhau giữa các lần chạy và có thể ảo giác, nên cần con người giám sát."

### Slide 6 — AI Agent giúp được gì ở từng khâu

> "Đặt AI Agent vào quy trình xử lý sự cố, em chia thành bốn khâu. Nhận cảnh báo: Agent tự khởi động khi có sự cố mới và lấy đúng kế hoạch xử lý. Thu thập dữ liệu: tự lấy log, chỉ số và đọc hiểu kết quả. Phân tích và khắc phục: so với ngưỡng, rẽ nhánh theo kế hoạch đã duyệt, khắc phục tạm hoặc chuyển cho kỹ sư. Ghi nhật ký và đóng sự cố: ghi lại hành động, tóm tắt và đóng sự cố."

### Slide 7 — Giải pháp: Planner và Executor

> "Đây là giải pháp tổng thể, theo mô hình của LLexus, gồm hai thành phần chính. Thứ nhất là Planner, chạy ngoại tuyến — tức là chạy ngay khi TSG được viết mới hoặc chỉnh sửa, không liên quan gì tới sự cố thật. Planner dùng LLM để đọc TSG và biến nó thành một Plan — một kế hoạch thực thi dạng lưu đồ, có kỹ sư duyệt lại trước khi đưa vào sử dụng. Thứ hai là Executor, chạy trực tuyến — nghĩa là chỉ kích hoạt khi có sự cố thật xảy ra. Nó lấy đúng Plan đã được duyệt sẵn và chạy theo từng bước, gần như không cần gọi LLM nữa. Cách tách này giúp phần tốn kém và rủi ro — là dùng LLM để hiểu TSG — chỉ xảy ra một lần có kiểm soát, còn phần lặp lại nhiều lần thì nhanh, rẻ và ổn định."

### Slide 8 — Planner và Human-in-the-loop

> "Planner là phần lập kế hoạch. AI đọc TSG, dựng các bước xử lý, tự kiểm tra lại và chỉ ra chỗ tài liệu còn thiếu hoặc mơ hồ. Kỹ sư xem kế hoạch, chú ý các nhánh rẽ và những bước tác động lớn; nếu chưa đạt thì sửa TSG rồi chạy lại, tới khi đạt thì duyệt. Ba điểm cần nhấn mạnh: TSG là nguồn chân lý, nên sửa tài liệu chứ không sửa thẳng kế hoạch; chỉ duyệt một lần lúc viết tài liệu chứ không duyệt ở từng sự cố; và đây là cơ chế Human-in-the-loop: AI đề xuất, kỹ sư quyết định."

### Slide 9 — Cấu trúc Plan: Action / Condition / Event

> "Một Plan gồm ba loại bước. Đây là phần rút gọn từ ví dụ trong bài báo: web server phản hồi chậm, và độ trễ đã vượt ngưỡng. Action step — hình chữ nhật xanh dương — thực thi một công cụ, ở đây là lấy mức dùng CPU qua Resource Metrics. Condition step — hình thoi màu vàng — đánh giá một điều kiện để rẽ nhánh: CPU có vượt 60% không. Nếu đúng thì dùng Admin Tool tăng số máy chủ, rồi đến Event step — màu xanh lá — chờ một giờ rồi đo lại. Nếu sai thì ghi tóm tắt và chuyển sự cố cho kỹ sư. Trong bài báo, sau bước chờ, Plan còn quay lại bước đo độ trễ, tức là Plan cho phép vòng lặp. Cấu trúc ba loại bước này cho phép Plan mô tả được cả những tình huống có rẽ nhánh và có chờ đợi."

### Slide 10 — Executor: làm đúng theo Plan đã duyệt

> "Khi sự cố thật xảy ra, Executor thực thi. Một, nó làm đúng kế hoạch: chạy lần lượt, rẽ nhánh theo điều kiện ghi sẵn, cùng tình huống thì đi cùng một đường. Hai, nó nhớ được tiến độ: lưu kết quả từng bước, có thể tạm dừng chờ thời gian hoặc chờ kỹ sư rồi chạy tiếp. Ba, AI được dùng có giới hạn: chỉ gọi LLM ở bước cần đọc hiểu, ví dụ đọc mô tả sự cố, còn luồng xử lý thì không do LLM quyết định. Mục tiêu là kỹ sư không phải đọc tài liệu giữa lúc sự cố, mọi hành động đều có nhật ký, và việc gì không xử lý được thì chuyển cho kỹ sư."

### Slide 11 — Kiến trúc triển khai của đề tài

> "Sang phần triển khai. Đây là kiến trúc em đề xuất, tương ứng Hình 4.1 trong báo cáo, gồm hai luồng. Luồng trên là ngoại tuyến: khi TSG được tạo hoặc sửa, TSG cùng danh sách thao tác được phép đi vào Planner. Planner dùng LLM qua ba phần là chọn thao tác, dựng khung và điền chi tiết, mỗi phần đều được tự kiểm tra. Plan sinh ra đi qua Plan Compiler — kiểm tra bằng quy tắc cố định, không dùng LLM — rồi đến kỹ sư duyệt. Nếu chưa đạt, kỹ sư sửa TSG và chạy lại Planner. Plan đã duyệt được lưu lại. Luồng dưới là trực tuyến: khi có sự cố mới, Executor lấy Plan đã duyệt và chạy từng bước, rẽ nhánh bằng biểu thức xác định, gọi các công cụ đã đăng ký và ghi lại mọi hành động vào nhật ký sự cố. Các nhãn LLM màu cam cho thấy LLM chỉ xuất hiện ở Planner và ở semantic tool trong phạm vi một bước. Đến đây em xin phép chạy demo trực tiếp."

> *Chạy demo trực tiếp sau slide 11.* Giới thiệu kịch bản trước khi bấm: dịch vụ thanh toán chậm vì pool kết nối tới cơ sở dữ liệu gần đầy (97%) do các phiên "idle in transaction" bị treo; đây là kịch bản giả định do báo cáo xây dựng, không phải case study của bài báo. Plan kiểm tra pool có vượt 90% không, có phiên treo quá 5 phút không, rồi đóng phiên hoặc tăng pool tạm thời, chờ 5 phút và đo lại để đóng sự cố hoặc leo thang. Việc tìm vì sao phiên bị treo là RCA, nằm ngoài Plan.
> *Gợi ý khi chạy demo (không có slide riêng):* nêu ba ý — Executor chạy lại 10 lần đều đi cùng một đường; Planner với mô hình 7B có lúc sinh Plan qua được Plan Compiler nhưng vẫn sai nhánh; vì vậy kỹ sư bắt buộc phải duyệt Plan. Nhắc rõ demo là bản đơn giản hóa viết lại từ mô tả bài báo, chạy trên môi trường giả lập.

### Slide 12 — Rủi ro, phân quyền và giới hạn

> "Cuối cùng là đánh giá rủi ro. Cột đầu là rủi ro ảo giác và cách kiến trúc kiểm soát: Plan sai thì có Validation, Plan Compiler và kỹ sư duyệt; LLM bịa công cụ thì Executor chỉ gọi công cụ đã đăng ký, còn Planner chỉ đề xuất công cụ còn thiếu để kỹ sư bổ sung; LLM hiểu sai log thì chỉ ảnh hưởng trong một bước, không làm lệch luồng. Bài báo cũng thừa nhận việc kiểm tra bằng LLM có tổng quát hóa được hay không vẫn là câu hỏi mở. Cột giữa là các nguyên tắc phân quyền — phần này là đề xuất của báo cáo, không phải của bài báo: Agent chỉ gọi công cụ đã đăng ký, công cụ được phân loại theo mức rủi ro, hành động rủi ro cao phải chờ kỹ sư xác nhận, thông tin xác thực không đưa vào prompt. Cột cuối là giới hạn: bài báo mới đánh giá sơ bộ, chưa đo được mức giảm MTTM; chỉ xử lý sự cố đã biết, có TSG; và tình huống trong demo là giả định, chưa chạy trên hệ thống thật. Tóm lại, AI Agent có thể biến tài liệu hướng dẫn thành hành động để nhằm rút ngắn MTTM, nhưng con người vẫn giữ quyền quyết định cuối cùng."

### Slide 13 — Cảm ơn và hỏi đáp

> "Em xin hết phần trình bày. Em cảm ơn thầy cô và các bạn đã lắng nghe, và rất mong nhận được câu hỏi, góp ý."

---

## III. Gợi ý câu hỏi phản biện có thể gặp (và hướng trả lời)

- **"LLexus có phải AI Agent thật sự không, hay chỉ là sinh kịch bản một lần?"** → Đúng là có một nghịch lý thú vị: phần "agentic" (suy luận, lập kế hoạch) chỉ diễn ra ở Planner (offline); lúc thực thi thật (online), hệ thống cố tình hoạt động xác định, gần như không còn tính agentic nữa — đây là lựa chọn kiến trúc có chủ đích để cân bằng giữa tính tự chủ và độ an toàn/chi phí, chứ không phải hạn chế về mặt công nghệ.
- **"Nếu TSG thay đổi liên tục thì sao?"** → Mỗi khi TSG được cập nhật, Planner sẽ chạy lại để sinh Plan mới; bài báo cũng nêu đây là một trong các lý do chính khiến nhóm phát triển chọn tiếp cận này thay vì viết code tự động hóa thủ công (vì TSG đổi quá thường xuyên).
- **"Giới hạn của nghiên cứu là gì?"** → Bài báo tự nhận còn ở giai đoạn đầu, chưa có đánh giá toàn diện trên quy mô lớn (số liệu MTTM thực tế), hiện chỉ tập trung vào sự cố do máy phát hiện (machine-generated incidents), và vẫn cần TSG viết tốt mới phát huy hiệu quả.
- **"Chi phí của cách tiếp cận này thế nào?"** (slide chi phí đã lược bỏ, dùng khi bị hỏi) → Bài báo đo chi phí sinh Plan bằng GPT-4-Turbo: $0,60 cho TSG Fabric Upgrade và $1,71 cho TSG Backup Stopped; khoảng 85% chi phí ở case đầu nằm ở trích chi tiết từng bước và kiểm tra. So với cách xử lý trực tuyến hoàn toàn (đọc lại TSG ở mỗi sự cố), bài báo giả định khoảng $1,15 mỗi lần xử lý TSG và khoảng $0,5 để xử lý 500KB log mỗi sự cố, và cho thấy LLexus hòa vốn sau rất ít sự cố, càng nhiều sự cố càng có lợi.
- **"Bài báo đã thử nghiệm LLexus ra sao?"** (slide case study của bài báo đã lược bỏ, dùng khi bị hỏi) → Ba case study. (1) Fabric Upgrade Fails, TSG công khai viết rõ ràng: Plan 5 bước sinh đúng ngay lần đầu, không cần sửa TSG. (2) Backup Policy Stops, TSG có bước điều kiện và bước chờ 2 phút: lần đầu LLM tự thêm bước leo thang sai, kỹ sư bổ sung vài dòng vào TSG thì bước đó bị bỏ; sinh lại 10 Plan thì cả 10 cùng cấu trúc. (3) Network Link, TSG nội bộ chất lượng thấp: Plan đầu chỉ 12 bước, thiếu nhiều nhánh; sau nhiều vòng sửa TSG, Plan đủ 21 bước. Bài học: chất lượng TSG quyết định chất lượng Plan.
