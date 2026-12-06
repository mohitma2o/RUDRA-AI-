"""Print p50/p95 latency for named voice-turn timeline marks."""

import argparse
import json
import statistics
from pathlib import Path


MARKS = (
    "server_stt_ms",
    "ws_audio_received",
    "route_done",
    "llm_first_token",
    "first_sentence_ready",
    "tts_first_byte",
    "audio_sent",
)


def percentile(values: list[float], percentile: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    position = (len(ordered) - 1) * percentile
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] * (1 - fraction) + ordered[upper] * fraction


def load_records(paths: list[Path]) -> list[dict]:
    records = []
    for path in paths:
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            marker = "[LatencyTurn] "
            if marker not in line:
                continue
            try:
                record = json.loads(line.split(marker, 1)[1])
            except json.JSONDecodeError:
                continue
            if isinstance(record, dict):
                records.append(record)
    return records


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("logs", nargs="+", type=Path)
    args = parser.parse_args()

    records = load_records(args.logs)
    if not records:
        print("No latency records found.")
        return

    print(f"Voice turns: {len(records)}")
    kinds = ("LLM", "fast_path", "typed")
    print("Perceived latency (client vad_end -> first playback):")
    for kind in kinds:
        values = [
            float(record["perceived_ms"])
            for record in records
            if record.get("turn_kind", "LLM") == kind
            and isinstance(record.get("perceived_ms"), (int, float))
        ]
        if values:
            print(
                f"{kind}: p50={percentile(values, 0.50):.0f}ms "
                f"p95={percentile(values, 0.95):.0f}ms"
            )
    for kind in kinds:
        kind_records = [
            record for record in records
            if record.get("turn_kind", "LLM") == kind
        ]
        if not kind_records:
            continue
        print(f"{kind} server stage durations:")
        for mark in MARKS:
            values = [
                float(record["timeline_ms"][mark])
                for record in kind_records
                if isinstance(record.get("timeline_ms"), dict)
                and isinstance(record["timeline_ms"].get(mark), (int, float))
            ]
            if not values:
                continue
            print(
                f"  {mark}: p50={percentile(values, 0.50):.0f}ms "
                f"p95={percentile(values, 0.95):.0f}ms"
            )


if __name__ == "__main__":
    main()
