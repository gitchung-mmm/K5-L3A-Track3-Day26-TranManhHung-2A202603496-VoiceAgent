"""Đo độ trễ tự động giữa UserStoppedSpeakingFrame và BotStartedSpeakingFrame (Bài nâng cao C).

Observer ghi thời gian từ lúc người dùng ngừng nói đến lúc bot bắt đầu phát âm thanh vào
``logs/transcript-<session>.jsonl``. Lệnh ``voice-agent latency logs/transcript-*.jsonl``
đọc các file này và tính trung bình, p50, p90, min, max.
"""

from __future__ import annotations

import math
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from .transcript import TranscriptLogger, read_transcript


@dataclass(frozen=True)
class LatencyStats:
    count: int
    mean_s: float
    p50_s: float
    p90_s: float
    min_s: float
    max_s: float


def percentile(sorted_values: list[float], pct: float) -> float:
    """Tính phân vị (0..100) theo nội suy tuyến tính trên danh sách đã sắp xếp."""
    if not sorted_values:
        raise ValueError("Danh sách rỗng, không tính được phân vị")
    if len(sorted_values) == 1:
        return sorted_values[0]
    rank = (pct / 100.0) * (len(sorted_values) - 1)
    lo = math.floor(rank)
    hi = math.ceil(rank)
    if lo == hi:
        return sorted_values[lo]
    weight = rank - lo
    return sorted_values[lo] * (1.0 - weight) + sorted_values[hi] * weight


def summarize_latencies(values: list[float]) -> LatencyStats:
    if not values:
        raise ValueError("Không có dữ liệu latency nào để thống kê")
    ordered = sorted(values)
    return LatencyStats(
        count=len(ordered),
        mean_s=sum(ordered) / len(ordered),
        p50_s=percentile(ordered, 50),
        p90_s=percentile(ordered, 90),
        min_s=ordered[0],
        max_s=ordered[-1],
    )


def extract_latencies(paths: Iterable[Path]) -> list[float]:
    """Đọc tất cả giá trị ``latency_s`` hợp lệ từ các file transcript JSONL."""
    values: list[float] = []
    for path in paths:
        for row in read_transcript(path):
            raw = row.get("latency_s")
            if isinstance(raw, (int, float)) and not isinstance(raw, bool) and raw >= 0:
                values.append(float(raw))
    return values


def build_latency_observer(
    transcript: TranscriptLogger,
    *,
    clock: Callable[[], float] = time.monotonic,
):
    """Tạo BaseObserver đo latency giữa UserStoppedSpeakingFrame và BotStartedSpeakingFrame."""
    from loguru import logger
    from pipecat.frames.frames import BotStartedSpeakingFrame, UserStoppedSpeakingFrame
    from pipecat.observers.base_observer import BaseObserver, FramePushed

    class LatencyObserver(BaseObserver):
        def __init__(self) -> None:
            super().__init__(observe_every_push=False)
            self._user_stopped_at: float | None = None
            self._turn_index: int = 0
            self.recorded_latencies: list[float] = []

        async def on_push_frame(self, data: FramePushed) -> None:
            if isinstance(data.frame, UserStoppedSpeakingFrame):
                self._user_stopped_at = clock()
            elif isinstance(data.frame, BotStartedSpeakingFrame) and (
                self._user_stopped_at is not None
            ):
                latency_s = round(max(0.0, clock() - self._user_stopped_at), 3)
                self._user_stopped_at = None
                self._turn_index += 1
                self.recorded_latencies.append(latency_s)
                transcript.write_event(
                    "latency",
                    turn=self._turn_index,
                    latency_s=latency_s,
                    latency_ms=round(latency_s * 1000),
                )
                logger.info("Turn {} latency: {:.3f}s", self._turn_index, latency_s)

    return LatencyObserver()
