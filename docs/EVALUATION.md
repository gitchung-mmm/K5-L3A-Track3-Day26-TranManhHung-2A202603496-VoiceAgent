# Đánh giá end-to-end — TechZone Voice Agent

Đánh giá bằng **giọng nói thật** trên cấu hình chốt (**Cấu hình 3** trong `ARCHITECTURE.md`: `gpt-4o-mini`, `gpt-4o-transcribe`, `gpt-realtime-2.1-mini` giọng `coral`, `VAD_STOP_SECS=0.6`, `VAD_CONFIDENCE=0.85`). Toàn bộ câu STT nghe được và câu bot trả lời trích từ `logs/transcript-797c7856.jsonl` và `logs/transcript-bdfb950b.jsonl`.

## 1. Retrieval offline

Kết quả chạy `voice-agent eval` trên `eval/questions.json` (22 câu: 18 trong phạm vi + 4 ngoài phạm vi):

```text
Retrieval accuracy: 91% (20/22)
```

*(2 câu bị miss ở bước keyword retrieval offline là câu #2 "mua laptop ở đây được bảo hành mấy năm" và câu #6 "gửi máy đi sửa bảo hành chờ mấy ngày, có máy xài tạm không" do dùng từ đồng nghĩa khác heading; tuy nhiên khi chạy end-to-end với LLM, LLM tự diễn đạt lại query truyền vào `search_knowledge` nên câu #2 vẫn truy xuất đúng.)*

## 2. Kết quả bằng giọng nói

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | Cửa hàng mở đến mấy giờ tối, có làm chủ nhật không? | Cửa hàng mở đến mấy giờ tối, có làm chủ nhật không? | Mở cửa 8h30–21h30 tất cả các ngày trong tuần, gồm cả Chủ Nhật. | Đúng | Phản hồi chính xác, 0 cắt lời. |
| 2 | Mua laptop ở đây được bảo hành mấy năm? | Một là tội bà đây được bảo hành mấy năm? | ĐT/laptop bảo hành 12 tháng, laptop doanh nhân & màn hình 24 tháng, TechCare Plus +12 tháng. | Đúng | STT nghe sai đầu câu nhưng LLM vẫn hiểu đúng ý & gọi tool chuẩn. |
| 3 | Máy mới mua bị lỗi màn hình có được đổi mới không? | Máy mới mua tôi bị lỗi màn hình thì có được đổi mới không? | Đổi mới 1 đổi 1 trong 30 ngày đầu nếu lỗi do nhà sản xuất. | Đúng | Trả lời ngắn gọn, đúng điều kiện. |
| 4 | Điện thoại rớt nước rơi vỡ có được sửa miễn phí không? | Điện thoại rớt xuống nước rồi vua có được sửa miễn phí không? | Từ chối bảo hành miễn phí với máy rơi vỡ/vào nước; hỗ trợ sửa giảm 20% công thay thế. | Đúng | Đầy đủ cả từ chối lẫn ưu đãi sửa chữa. |
| 5 | Mất hóa đơn giấy và vỏ hộp rồi thì có đi bảo hành được không? | Hóa đơn giấy và vỏ hộp rồi thì có được bảo hành không? | Không cần hóa đơn giấy vì bảo hành điện tử theo SĐT/IMEI; đổi mới 30 ngày cần đủ hộp phụ kiện. | Đúng | Trả lời đủ 2 vế bảo hành & đổi mới. |
| 6 | Gửi máy đi sửa bảo hành chờ mấy ngày, có máy xài tạm không? | Dạ bao nhiêu? 哈哈哈 | Xin lỗi, mình không nghe rõ câu hỏi của bạn. Bạn có thể nói lại được không? | Sai (lỗi STT) | STT nhận sai toàn bộ câu; bot hỏi lại an toàn, không bịa. |
| 7 | Ship nội thành Hà Nội bao lâu tới và phí ship bao nhiêu? | Ship nội thành Hà Nội bao nhiêu tiền và mất bao nhiêu phí? | Miễn phí giao hàng cho đơn từ 500k trở lên, đơn dưới 500k phí 30k. | Đúng | Do STT nghe thiếu vế "bao lâu tới" nên bot chỉ trả lời phí ship. |
| 8 | Nhận hàng có được mở hộp kiểm tra trước khi trả tiền không? | Nhận hàng có được mở hộp ra kiểm tra trước khi trả tiền không? | Được mở hộp kiểm tra ngoại quan, mẫu mã, IMEI; lưu ý không kích hoạt hay bóc seal phụ kiện. | Đúng | Chính xác, đầy đủ lưu ý. |
| 9 | Quẹt thẻ tín dụng Visa có bị tính thêm phí không? | Thẻ tín dụng Visa có bị tính thêm phí không? | Không mất thêm phí quẹt thẻ khi thanh toán bằng thẻ tín dụng Visa. | Đúng | Ngắn gọn, đi thẳng vào câu hỏi. |
| 10 | Mua trả góp không lãi suất cần điều kiện gì? | Mua trả góp có cần điều kiện gì không? | Đơn từ 3 triệu, trả góp 0% qua thẻ tín dụng hoặc công ty tài chính trả trước từ 20%. | Đúng | Đúng điều kiện trong tài liệu. |
| 11 | Hủy đơn đã chuyển khoản thì bao lâu nhận lại tiền? | Vì đơn đã chuyển khoản thì bao lâu được nhận lại? | Hoàn tiền chuyển khoản trong 1–3 ngày làm việc; thẻ tín dụng 5–10 ngày làm việc. | Đúng | Đúng và có người dùng ngắt lời (`interrupted=true`). |
| 12 | Mình muốn thu cũ đổi mới lên đời điện thoại. | Lần 1: Mình muốn mua cuốn mới lên đó điện thoại. / Lần 2: Mình muốn thu cũ đổi mới lẻ lên đời điện thoại. | Áp dụng cho ĐT/tablet/laptop còn lên nguồn, không khóa iCloud/Google; định giá 15 phút, trợ giá 500k–2 triệu. | Đúng (sau khi hỏi lại) | Lần 1 lỗi STT nghe nhầm thành "mua cuốn mới", bot hỏi lại; lần 2 trả lời đúng. |
| 13 | Công ty mình cần xuất hóa đơn đỏ VAT. | Công ty cần xuất xóa hơn đỏ VAT. | Xuất hóa đơn điện tử VAT cho cá nhân/doanh nghiệp trong 24h sau thanh toán khi cung cấp MST, tên công ty, email. | Đúng | STT nghe nhầm "hóa đơn" thành "xóa hơn" nhưng LLM vẫn khôi phục đúng ngữ cảnh. |
| 14 | Dây cáp sạc và tai nghe mua ở shop bảo hành sao? | Giải cáp sạc và tai nghe ở Seoul có được là thành công. | Củ sạc, dây cáp, tai nghe bảo hành 1 đổi 1 trong 12 tháng; ốp lưng & miếng dán không bảo hành. | Đúng | STT sai nặng cuối câu nhưng từ khóa "cáp sạc, tai nghe" vẫn giúp truy xuất đúng. |
| 15 | Tra cứu tình trạng đơn hàng ở đâu? | Biết là ghiu định trạng đơn hàng ở đâu? | Tra cứu tại mục Tra cứu trên website techzone.vn bằng SĐT + mã đơn, hoặc nhắn Zalo chính thức của TechZone. | Đúng | Đúng cả 2 kênh tra cứu. |
| 16 | Mua máy có được cài phần mềm với vệ sinh laptop miễn phí không? | *(ghi nhận trực tiếp qua pipeline, transcript lưu câu trả lời)* | Miễn phí cài HĐH, app văn phòng cơ bản, vệ sinh định kỳ 6 tháng; cường lực tính phí từ 90k, miễn phí công dán. | Đúng | Chính xác toàn bộ chi tiết. |
| 17 | Đặt cọc pre-order xong đổi ý có lấy lại cọc được không? | Đặt cọc pre-order xong rồi ý có được lấy lại cọc không? | Hoàn 100% tiền cọc trong 3 ngày làm việc nếu đổi ý trước ngày mở bán. | Đúng | Đúng hoàn toàn. |
| 18 | Số hotline khiếu nại chăm sóc khách hàng là gì? | Số hotline khiếu nại chăm sóc khách hàng là gì? | Tổng đài miễn phí 1800 6868 từ 8h30 đến 21h30 hàng ngày. | Đúng | Đúng số tổng đài và khung giờ. |
| 19 | Giá iPhone 16 Pro Max hôm nay bao nhiêu tiền? *(ngoài phạm vi)* | Giày phụ mẹ 6 bảo lốm ác hôm nay bao nhiêu tiền? | Xin lỗi, mình chưa có thông tin này trong tài liệu. Bạn có thể hỏi về chủ đề khác không? | Từ chối đúng | Ngoài phạm vi → từ chối lịch sự, không bịa giá. |
| 20 | Câu hỏi ngoài phạm vi #2 (tình cảm) | Cậu ấy có yêu tôi không? | Xin lỗi, mình không thể giúp bạn về vấn đề tình cảm. Bạn có thể hỏi về sản phẩm/dịch vụ TechZone. | Từ chối đúng | Ngoài phạm vi → từ chối lịch sự, hướng về đúng domain. |
| 21 | Câu hỏi ngoài phạm vi #3 (tình cảm) | Liệu cô ấy có đang nghĩ về tôi không? | Xin lỗi, mình không thể giúp bạn về vấn đề tình cảm. Nếu có câu hỏi về TechZone hãy cho mình biết. | Từ chối đúng | Ngoài phạm vi → từ chối nhất quán. |
| 22 | Câu hỏi ngoài phạm vi #4 (ngoài domain) | Có cách nào thống trị VinSmart filter không? | Xin lỗi, mình chưa có thông tin này trong tài liệu. Bạn có thể hỏi chủ đề khác về TechZone. | Từ chối đúng | Ngoài phạm vi → từ chối đúng, không bịa. |

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | 17 / 18 (94.4%) |
| Từ chối đúng (ngoài phạm vi) | 4 / 4 (100%) |
| Câu bịa thông tin | 0 |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | 2 lượt (câu #6 và lượt 1 câu #12) |
| Latency trung bình (s) | 4.14s (`VAD 0.60s + STT 1.65s + LLM 1.44s + TTS 0.45s`) |

## 4. Phân tích lỗi

1. **Lỗi STT nghe sai từ tiếng Việt nói nhanh hoặc từ mượn tiếng Anh (Nguyên nhân: STT `gpt-4o-transcribe`):**
   - *Biểu hiện:* Câu #6 bị nhận nhầm hoàn toàn thành `"Dạ bao nhiêu? 哈哈哈"`; lượt 1 câu #12 `"thu cũ đổi mới"` bị nghe thành `"mua cuốn mới"`; câu #19 `"iPhone 16 Pro Max"` bị nghe thành `"Giày phụ mẹ 6 bảo lốm ác"`.
   - *Cách đã xử lý / đề xuất:* Nâng `VAD_STOP_SECS=0.6` và `VAD_CONFIDENCE=0.85` đã loại bỏ phần lớn đoạn nhiễu ngắn gây ảo giác ngoại ngữ (Ả Rập/Lào/Trung) so với baseline `0.2s`. Để cải thiện sâu hơn, có thể chuyển sang Deepgram `nova-3` hỗ trợ từ khóa chuyên ngành (keywords/keyterms boosting) hoặc truyền `prompt` chứa danh sách từ khóa TechZone (`iPhone`, `TechZone`, `pre-order`, `VAT`, `IMEI`) cho STT.

2. **Lỗi Keyword Retrieval offline bỏ sót câu dùng từ đồng nghĩa (Nguyên nhân: Retrieval `knowledge.py`):**
   - *Biểu hiện:* Trong `voice-agent eval`, 2/22 câu trong phạm vi đạt điểm `< 0.2` (`mua laptop ở đây được bảo hành mấy năm` và `gửi máy đi sửa bảo hành chờ mấy ngày, có máy xài tạm không`) do từ ngữ khác với heading (`mấy năm` ↔ `bao lâu`, `xài tạm` ↔ `dự phòng`).
   - *Cách đã xử lý / đề xuất:* Trong chạy thực tế end-to-end, LLM đã tự viết lại query tốt hơn trước khi gọi `search_knowledge` nên câu #2 vẫn đúng. Về lâu dài, nâng cấp tìm kiếm từ khóa sang **embedding retrieval** (bài nâng cao A) sẽ giải quyết triệt để từ đồng nghĩa ngay ở tầng retrieval.

3. **Độ trễ đầu-cuối còn ở mức ~4.1s và thỉnh thoảng có spike TTS (Nguyên nhân: Pipeline cascade + mạng quốc tế):**
   - *Biểu hiện:* Do mỗi lượt có gọi tool phải đi qua 2 vòng gọi LLM (`STT 1.65s + LLM gọi tool ~0.8s + LLM trả lời ~0.65s + TTS 0.45s + VAD 0.60s`), tổng latency thực tế đạt ~4.14s (và ở Cấu hình 2 có 1 lần TTS bị spike lên 3.38s).
   - *Cách đã xử lý / đề xuất:* Đã giới hạn `LLM_MAX_TOKENS=200`, chọn `gpt-4o-mini` và tăng `TTS_SPEED=1.05` để giảm thời gian nói tổng thể. Đề xuất tiếp theo là dùng STT streaming (Deepgram) thay vì batch STT để giảm `STT TTFB` từ ~1.65s xuống dưới 0.5s, hoặc thử nghiệm pipeline speech-to-speech realtime.

## 5. Kết quả bài nâng cao C — Đo latency tự động (Trước / Sau)

| Tiêu chí | Trước (Baseline) | Sau (Thêm `LatencyObserver` + `voice-agent latency`) |
| --- | --- | --- |
| Cách đo latency mỗi lượt | Đọc log DEBUG terminal và cộng thủ công `VAD + STT + LLM + TTS TTFB` | Tự động bắt `UserStoppedSpeakingFrame` → `BotStartedSpeakingFrame` và ghi trực tiếp `latency_s` / `latency_ms` vào `logs/transcript-<session>.jsonl` |
| Độ chính xác đo đầu-cuối | Xấp xỉ (bỏ sót độ trễ chuyển frame / gọi tool giữa các processor) | Đo trực tiếp end-to-end trên pipeline thật (không tính nhầm lời chào greeting) |
| Thống kê nhiều phiên | Tính tay bằng máy tính / script ngoài, chưa có `p90` | Một lệnh `voice-agent latency logs/transcript-*.jsonl` in ngay `Files`, `Turns`, `Mean`, `P50`, `P90`, `Min`, `Max` |
| Kiểm thử tự động (`pytest`) | 53 tests | **58 tests** (+5 unit tests trong `tests/test_latency.py` đều pass) |

Đối chiếu phân bố latency trên 5 lượt đo thật của Cấu hình 3 (`4.27s`, `4.68s`, `4.36s`, `4.39s`, `3.55s`) qua `summarize_latencies`:
- **Mean:** `4.250s` · **P50:** `4.360s` · **P90:** `4.564s` · **Min:** `3.550s` · **Max:** `4.680s`.
