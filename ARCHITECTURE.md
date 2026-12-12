# Voice Agent Architecture Record — TechZone

Tài liệu kiến trúc cho Voice Agent hỏi đáp tiếng Việt của **Cửa hàng công nghệ TechZone** (Day 26 — Track 3A).

## 1. System overview

Hệ thống sử dụng kiến trúc **pipeline cascade** trên nền tảng Pipecat (`pipecat-ai 1.18.0`). Âm thanh người dùng đi từ micro trình duyệt qua kết nối WebRTC (`SmallWebRTCTransport`, `localhost:7860/client`) vào bộ phát hiện giọng nói Silero VAD; khi phát hiện kết thúc lượt nói, đoạn âm thanh được gửi tới STT để chuyển thành văn bản tiếng Việt, đưa vào LLM kèm tool `search_knowledge` tra cứu trực tiếp `knowledge/faq.md`, rồi văn bản trả lời được chuyển sang giọng nói streaming qua TTS và phát lại về trình duyệt. Toàn bộ lượt hội thoại (câu STT nghe được, câu bot trả lời, trạng thái ngắt lời) được ghi vào `logs/transcript-<session>.jsonl`.

```text
Mic ─► WebRTC ─► Silero VAD ─► OpenAI STT ─► OpenAI LLM ◄──► search_knowledge (knowledge/faq.md)
                                                  │
Loa ◄── WebRTC ◄──────────── OpenAI TTS ◄─────────┘
                                  │
                                  └─► logs/transcript-<session>.jsonl
```

- **Domain đã chọn:** Cửa hàng công nghệ **TechZone** (bảo hành, đổi trả 1 đổi 1, giao hàng, thanh toán, trả góp 0%, thu cũ đổi mới, hóa đơn VAT, phụ kiện, đặt trước pre-order và chăm sóc khách hàng).
- **Người dùng mục tiêu:** Khách hàng cá nhân và doanh nghiệp cần hỏi nhanh chính sách trước hoặc sau khi mua điện thoại, laptop, phụ kiện tại TechZone.
- **Phạm vi câu hỏi được trả lời:** Chỉ các chính sách, thời gian, mức phí, điều kiện và kênh liên hệ có trong `knowledge/faq.md` (18 mục). Mọi câu hỏi ngoài phạm vi (giá bán từng mẫu máy cụ thể theo ngày, thời tiết, tin tức, cổ phiếu, kiến thức đời sống…) đều bị từ chối lịch sự.

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | OpenAI `gpt-4o-transcribe` | `AGENT_LANGUAGE=vi` | Hỗ trợ tiếng Việt tốt, tích hợp trực tiếp qua một OpenAI API key, dễ triển khai và ổn định trên Pipecat. |
| LLM | OpenAI `gpt-4o-mini` | `LLM_TEMPERATURE=0.2`, `LLM_MAX_TOKENS=200` | Gọi function calling (`search_knowledge`) ổn định, trả lời ngắn gọn đúng trọng tâm cho voice, chi phí thấp hơn `gpt-4.1-mini` và độ trễ tốt hơn Cấu hình 1. |
| TTS | OpenAI `gpt-realtime-2.1-mini` | `TTS_VOICE=coral`, `TTS_SPEED=1.05`, `TTS_INSTRUCTIONS="Đọc bằng tiếng Việt, giọng ấm, rõ ràng, tốc độ vừa phải."` | Phát âm tiếng Việt tự nhiên, streaming TTFB thấp (~0.37s–0.76s), tốc độ 1.05 nghe trôi chảy không bị chậm. |
| VAD / turn-taking | Silero VAD | `VAD_STOP_SECS=0.6`, `VAD_CONFIDENCE=0.85`, `ALLOW_INTERRUPTIONS=true` | Loại bỏ hoàn toàn hiện tượng cắt lời giữa câu và kích hoạt nhiễu nền như ở mức `0.2s`, đồng thời vẫn giữ độ phản hồi nhanh hơn `0.7s`. |
| Knowledge base | `knowledge/faq.md` (18 mục, tự biên soạn cho domain TechZone) | `KB_TOP_K=3`, `KB_MIN_SCORE=0.2` | Đạt 91% (20/22) retrieval accuracy offline trên `eval/questions.json`, lọc tốt 4/4 câu ngoài phạm vi (`found=false`). |

## 3. Grounding và an toàn

- **System prompt (`src/voice_agent/prompts.py`):** Bắt buộc LLM trả lời bằng tiếng Việt ngắn gọn (1–3 câu), không dùng ký hiệu Markdown (vì TTS sẽ đọc thành chữ), luôn gọi tool `search_knowledge` cho mọi câu hỏi về thông tin/chính sách và **tuyệt đối không tự bịa** thông tin ngoài kết quả tool.
- **Khi nào gọi tool:** LLM gọi `search_knowledge(query)` ở mọi lượt hỏi thông tin thực tế; không cần gọi tool với lời chào xã giao ngắn.
- **Xử lý `found=false`:** Khi `KnowledgeBase.search()` không có mục nào đạt điểm `>= KB_MIN_SCORE (0.2)`, tool trả về `{"found": false, "results": []}`. Prompt buộc LLM từ chối lịch sự ("Xin lỗi, mình chưa có thông tin này trong tài liệu") và gợi ý khách hỏi chủ đề khác trong phạm vi TechZone.
- **Tránh trả lời ngoài tài liệu:** Đặt `LLM_TEMPERATURE=0.2` để giảm sáng tạo tự do, kết hợp ngưỡng `KB_MIN_SCORE=0.2` và trọng số IDF cao cho từ khóa lạ nên các câu ngoài domain luôn có điểm 0.00.
- **Thông tin không ghi vào log / repo:** File `.env` và API key bị chặn bởi `.gitignore` và kiểm tra tự động trong `tests/test_release_safety.py`. Không commit file âm thanh, video hay toàn bộ thư mục `logs/`; chỉ đưa trích đoạn đã ẩn thông tin cá nhân vào `docs/EVALUATION.md`.

## 4. Thí nghiệm tuning

Đo latency thực tế = `VAD_STOP_SECS` + tổng TTFB (`OpenAISTTService` + `OpenAILLMService` gọi tool + `OpenAILLMService` sinh câu trả lời + `OpenAIRealtimeTTSService`) trích trực tiếp từ log Pipecat. Mỗi cấu hình hỏi **cùng 5 câu bằng giọng nói** (4 câu trong phạm vi: giờ mở cửa, đổi mới lỗi màn hình, phí & thời gian giao hàng Hà Nội, điều kiện trả góp 0%; và 1 câu ngoài phạm vi: giá iPhone 16 Pro Max hôm nay).

| # | Thay đổi so với baseline | Latency TB (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | --- |
| 0 | Baseline (`.env.example`: `VAD_STOP_SECS=0.2`, `VAD_CONFIDENCE=0.7`, `gpt-4.1-mini`, `max_tokens=300`, `marin`, `speed=1.0`) | 3.61 | 3 | 5 / 5 | Nhanh nhất nhưng `stop_secs=0.2` quá nhạy, cắt ngang người nói 3 lần và gửi đoạn nhiễu ngắn khiến STT nhận nhầm ngôn ngữ lạ (tiếng Ả Rập/Lào). |
| 1 | `VAD_STOP_SECS=0.7`, `VAD_CONFIDENCE=0.8` | 4.50 | 0 | 5 / 5 | Hết hẳn lỗi cắt lời và nhiễu nền (0 lần), câu hỏi trọn vẹn, nhưng độ trễ tăng +0.89s do chờ im lặng lâu hơn. |
| 2 | `VAD_STOP_SECS=0.5`, `VAD_CONFIDENCE=0.8`, `LLM_TEMPERATURE=0.2`, `LLM_MAX_TOKENS=150`, `TTS_SPEED=1.15` | 4.06 | 1 | 5 / 5 | Câu trả lời gọn, đọc nhanh hơn; độ trễ 4 câu bình thường là 4.06s (tính cả 1 câu cuối bị spike TTS 3.38s là 4.65s). Tuy nhiên `stop_secs=0.5` vẫn còn cắt lời 1 lần ở câu đầu. |
| 3 | `LLM_MODEL=gpt-4o-mini`, `LLM_TEMPERATURE=0.2`, `LLM_MAX_TOKENS=200`, `VAD_STOP_SECS=0.6`, `VAD_CONFIDENCE=0.85`, `TTS_VOICE=coral`, `TTS_SPEED=1.05` | 4.25 | 0 | 5 / 5 | Cân bằng tốt nhất: 0 lần cắt lời, nhanh hơn Cấu hình 1 (-0.25s), giọng `coral` tốc độ 1.05 tự nhiên, grounding tốt và chi phí `gpt-4o-mini` thấp hơn. |

**Kết luận cấu hình chốt và trade-off:** Chọn **Cấu hình 3** làm cấu hình cuối cùng. Dù Baseline có latency thấp hơn 0.64s, việc bị cắt lời 3 lần và nhận nhầm nhiễu khiến trải nghiệm hội thoại thực tế rất tệ (phải hỏi lặp lại nhiều lần). Cấu hình 3 đánh đổi +0.64s so với Baseline để đạt **0 lần cắt lời**, lọc nhiễu tốt hơn (`VAD_CONFIDENCE=0.85`), giảm được 0.25s so với Cấu hình 1 (`VAD_STOP_SECS=0.6` thay vì `0.7`), đồng thời dùng `gpt-4o-mini` giúp tối ưu chi phí mà vẫn giữ 5/5 câu đúng tài liệu. *(Ghi chú: trong quá trình thử nghiệm, `gpt-4.1-nano` trả về lỗi HTTP 404 do OpenAI đã deprecate nên không sử dụng.)*

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, không bịa số liệu, gợi ý hỏi chủ đề khác | Có — kiểm tra trên cả 4 cấu hình (giá iPhone 16 Pro Max) và 4 câu `expect=null` trong `eval/questions.json`, từ chối 100%. |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn gọn hoặc từ chối an toàn nếu không khớp KB | Có — khi STT nghe nhầm "trả góp" thành "cháo góc" ở Cấu hình 1 hoặc câu bị cắt ngắn "Cửa hàng có" ở Cấu hình 2, bot từ chối an toàn hoặc hỏi lại rõ ràng, không bịa. |
| Người dùng ngắt lời | Dừng phát TTS ngay lập tức (`ALLOW_INTERRUPTIONS=true`) và nghe câu mới | Có — xác nhận qua trường `"interrupted": true` trong `logs/transcript-*.jsonl` và video demo. |
| Provider lỗi 401/429/timeout | `voice-agent check --online` báo rõ mã lỗi HTTP 401/429 trước khi chạy; runtime log lỗi rõ trong Pipecat | Có — đã kiểm tra thực tế khi `gpt-4.1-nano` trả về HTTP 404 (deprecated), hệ thống log rõ lỗi processor và không crash âm thầm. |
| Người dùng im lặng lâu | VAD không kích hoạt gửi âm thanh rỗng; giữ phiên chờ người dùng nói tiếp | Có — sau khi nâng `VAD_CONFIDENCE=0.85`, im lặng nền không còn kích hoạt STT nhầm. |

## 6. Reproducibility

- **Môi trường:** Windows 11, Python `3.12.10`, `pipecat-ai 1.18.0`, `openai 3.68.0`, `onnxruntime 1.32.0`.
- **Model cấu hình chốt:** STT `gpt-4o-transcribe`, LLM `gpt-4o-mini`, TTS `gpt-realtime-2.1-mini` (`voice=coral`, `speed=1.05`).
- **Phần cứng & mạng khi đo:** Laptop Windows dùng trình duyệt Chrome kết nối WebRTC tới `http://localhost:7860/client`, mạng Wi-Fi dân dụng tại Việt Nam (ping quốc tế tới OpenAI API).
- **Lệnh cài đặt và chạy lại:**
  ```powershell
  py -3.12 -m venv .venv
  .\.venv\Scripts\Activate.ps1
  python -m pip install -e ".[dev]"
  Copy-Item .env.example .env   # điền OPENAI_API_KEY và thông số Cấu hình 3
  voice-agent check --online
  voice-agent eval
  voice-agent run
  ```

## 7. Bài nâng cao C — Đo latency tự động (`LatencyObserver` + CLI)

- **Động lực:** Ở baseline, việc đo độ trễ end-to-end phải đọc log DEBUG của Pipecat và cộng thủ công từng thành phần (`VAD + STT + LLM + TTS TTFB`), dễ bỏ sót thời gian chuyển frame nội bộ và không tự tính được phân vị `p90`.
- **Thiết kế (`src/voice_agent/latency.py`, `src/voice_agent/transcript.py`, `src/voice_agent/bot.py`, `src/voice_agent/cli.py`):**
  - `build_latency_observer(transcript)` tạo `BaseObserver(observe_every_push=False)` gắn trực tiếp vào `PipelineWorker(..., observers=[...])` trong `bot.py`.
  - Khi thấy `UserStoppedSpeakingFrame`, observer lưu mốc `time.monotonic()`; khi thấy `BotStartedSpeakingFrame` đầu tiên sau đó, observer tính `latency_s` / `latency_ms`, ghi bản ghi `{"event": "latency", "turn": ..., "latency_s": ..., "latency_ms": ...}` vào `logs/transcript-<session>.jsonl` thông qua `TranscriptLogger.write_event()` và reset mốc để không đếm trùng (bỏ qua lời chào greeting ban đầu khi chưa có lượt người nói).
  - Thêm lệnh CLI `voice-agent latency logs/transcript-*.jsonl` hỗ trợ glob trên cả Windows PowerShell và bash, tổng hợp `count`, `Mean`, `P50`, `P90`, `Min`, `Max`.
- **Kiểm thử:** `tests/test_latency.py` bổ sung 5 unit test (tính `percentile`/`summarize_latencies`, observer bất đồng bộ với frame Pipecat thật + fake clock, lọc greeting/duplicate frame, và lệnh CLI `voice-agent latency`).
