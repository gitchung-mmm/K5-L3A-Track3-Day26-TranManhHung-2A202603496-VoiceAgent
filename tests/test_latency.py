from __future__ import annotations

import pytest
from pipecat.frames.frames import BotStartedSpeakingFrame, UserStoppedSpeakingFrame
from pipecat.observers.base_observer import FramePushed
from pipecat.processors.frame_processor import FrameDirection

from voice_agent.cli import main as cli_main
from voice_agent.latency import (
    build_latency_observer,
    extract_latencies,
    percentile,
    summarize_latencies,
)
from voice_agent.transcript import TranscriptLogger, read_transcript


def _frame_event(frame) -> FramePushed:
    return FramePushed(
        source=None,  # type: ignore[arg-type]
        destination=None,  # type: ignore[arg-type]
        frame=frame,
        direction=FrameDirection.DOWNSTREAM,
        timestamp=0,
        first_push=True,
    )


def test_percentile_and_summarize():
    values = [1.0, 2.0, 3.0, 4.0, 5.0]
    assert percentile(values, 50) == pytest.approx(3.0)
    assert percentile(values, 90) == pytest.approx(4.6)

    stats = summarize_latencies([4.0, 1.0, 5.0, 2.0, 3.0])
    assert stats.count == 5
    assert stats.mean_s == pytest.approx(3.0)
    assert stats.p50_s == pytest.approx(3.0)
    assert stats.p90_s == pytest.approx(4.6)
    assert stats.min_s == pytest.approx(1.0)
    assert stats.max_s == pytest.approx(5.0)


def test_summarize_rejects_empty():
    with pytest.raises(ValueError):
        summarize_latencies([])


@pytest.mark.asyncio
async def test_latency_observer_records_turns_and_ignores_greeting(tmp_path):
    now = [100.0]
    transcript = TranscriptLogger("lat001", log_dir=tmp_path)
    observer = build_latency_observer(transcript, clock=lambda: now[0])

    # Greeting khi mới kết nối (chưa có UserStoppedSpeakingFrame) -> không ghi latency.
    await observer.on_push_frame(_frame_event(BotStartedSpeakingFrame()))
    assert observer.recorded_latencies == []

    # Lượt 1: user dừng nói ở t=100.0, bot bắt đầu nói ở t=102.345 -> 2.345s
    await observer.on_push_frame(_frame_event(UserStoppedSpeakingFrame()))
    now[0] = 102.345
    await observer.on_push_frame(_frame_event(BotStartedSpeakingFrame()))
    # BotStartedSpeakingFrame lặp lại không bị ghi đúp
    now[0] = 103.0
    await observer.on_push_frame(_frame_event(BotStartedSpeakingFrame()))

    # Lượt 2: user dừng nói ở t=110.0, bot bắt đầu nói ở t=113.5 -> 3.5s
    now[0] = 110.0
    await observer.on_push_frame(_frame_event(UserStoppedSpeakingFrame()))
    now[0] = 113.5
    await observer.on_push_frame(_frame_event(BotStartedSpeakingFrame()))

    assert observer.recorded_latencies == [2.345, 3.5]
    rows = read_transcript(transcript.path)
    assert len(rows) == 2
    assert rows[0]["event"] == "latency"
    assert rows[0]["turn"] == 1
    assert rows[0]["latency_s"] == 2.345
    assert rows[0]["latency_ms"] == 2345
    assert rows[1]["turn"] == 2
    assert rows[1]["latency_s"] == 3.5
    assert extract_latencies([transcript.path]) == [2.345, 3.5]


def test_cli_latency_prints_mean_and_p90(tmp_path, capsys):
    log1 = TranscriptLogger("s1", log_dir=tmp_path)
    log1.write("user", "xin chào")
    log1.write_event("latency", turn=1, latency_s=2.0, latency_ms=2000)
    log1.write_event("latency", turn=2, latency_s=3.0, latency_ms=3000)

    log2 = TranscriptLogger("s2", log_dir=tmp_path)
    log2.write_event("latency", turn=1, latency_s=4.0, latency_ms=4000)

    rc = cli_main(["latency", str(tmp_path / "transcript-*.jsonl")])
    out = capsys.readouterr().out
    assert rc == 0
    assert "Files: 2 | Turns: 3" in out
    assert "Mean: 3.000s" in out
    assert "P90 : 3.800s" in out


def test_cli_latency_handles_missing_records(tmp_path, capsys):
    log = TranscriptLogger("empty", log_dir=tmp_path)
    log.write("user", "không có latency")
    rc = cli_main(["latency", str(log.path)])
    assert rc == 1
    assert "Không có bản ghi latency" in capsys.readouterr().out
