import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

FIELDS = ("initial", "action", "camera", "handoff", "packaging", "overlay", "sound")


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1048576), b""):
            sha.update(block)
    return sha.hexdigest()


def measure(video, folder, threshold):
    if not video.is_file() or not 0 < threshold <= 1:
        raise ValueError("检查本地视频文件和切点阈值")
    sha = digest(video)
    streams = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-of", "json", video
    ]))["streams"]
    visual = next((s for s in streams if s["codec_type"] == "video"
                   and not s["disposition"]["attached_pic"]), None)
    if not visual:
        raise ValueError("缺少视频流")
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", video,
           "-map", f"0:{visual['index']}", "-vf",
           "select='gte(scene,0)',metadata=print:file=scores.txt,scale='min(720,iw)':-2",
           "-fps_mode", "passthrough", "-start_number", "0", "-q:v", "2", "%06d.jpg"]
    if audio:
        cmd.extend(["-map", "0:a:0", "-ac", "1", "-ar", "24000", "audio.wav"])
    subprocess.run(cmd, cwd=folder, check=True)
    rows = (folder / "scores.txt").read_text().splitlines()
    scores = [float(row.split("=")[1]) for row in rows if row.startswith("lavfi.scene_score=")]
    frames = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", str(visual["index"]),
        "-show_frames", "-show_entries", "frame=best_effort_timestamp_time,duration_time,pkt_duration_time",
        "-of", "json", video
    ]))["frames"]
    if not frames or len(scores) != len(frames) or len(list(folder.glob("*.jpg"))) != len(frames):
        raise ValueError("画面与时间戳不匹配")
    times = [float(f["best_effort_timestamp_time"]) for f in frames]
    pts = [round(t - times[0], 6) for t in times]
    last = frames[-1]
    duration = last.get("duration_time") or last.get("pkt_duration_time")
    end = pts[-1] + float(duration) if duration else float(visual["duration"])
    if any(a >= b for a, b in zip(pts, pts[1:] + [end])):
        raise ValueError("无法确认展示时间")
    starts = [0] + [i for i in range(1, len(scores)) if scores[i] >= threshold]
    shots = []
    for start, stop in zip(starts, starts[1:] + [len(pts)]):
        shots.append({"start": start, "stop": stop, "keys": sorted({start, (start+stop)//2, stop-1})})
    offset = None
    if audio and "start_time" in audio:
        offset = round(float(audio["start_time"]) - times[0], 6)
    if digest(video) != sha:
        raise ValueError("分析期间原片发生变化")
    return dict(sha256=sha, threshold=threshold, pts=pts, end=round(end, 6),
                opening=[i for i, t in enumerate(pts) if t < 2], shots=shots,
                audio=bool(audio), audio_offset=offset)


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def scan(video, folder, threshold):
    if not video.is_file():
        raise ValueError("缺少本地视频文件")
    folder.mkdir(mode=0o700)
    data = measure(video, folder, threshold)
    save(folder / "evidence.json", data)
    shots = []
    for item in data["shots"]:
        shot = dict.fromkeys(FIELDS, "")
        shot.update(start=item["start"], events=[])
        if not data["audio"]:
            shot["sound"] = "无音轨"
        shots.append(shot)
    save(folder / "review.json", dict(sha256=data["sha256"], shots=shots))


TIME = re.compile(r"\d+[:：]\d+|\d+(?:\.\d+)?\s*(?:秒|毫秒|帧|ms\b|s\b)|第[一二三四五六七八九十百零两]+[秒帧]", re.I)
ABSENT = {"未知", "无", "无音轨"}


def phrase(value, *, visual=False, literal=False):
    if (not isinstance(value, str) or not value.strip() or value.splitlines() != [value]
            or value.strip().lower() in {"待填", "待确认", "待核验", "todo", "tbd", "...", "…", "?", "？"}):
        raise ValueError("请填写逐镜观察")
    if visual and value.strip() in ABSENT:
        raise ValueError("请描述可见状态")
    if not literal and TIME.search(value):
        raise ValueError("细动作时间只按事件帧复核")


def render(video, folder, output):
    data = json.loads((folder / "evidence.json").read_text(encoding="utf-8"))
    review = json.loads((folder / "review.json").read_text(encoding="utf-8"))
    if digest(video) != review["sha256"] or len(review["shots"]) != len(data["shots"]):
        raise ValueError("原片或镜数不符")
    with tempfile.TemporaryDirectory() as tmp:
        measured = measure(video, Path(tmp), data["threshold"])
        if measured != data or any(digest(p) != digest(folder / p.name)
                                   for p in Path(tmp).iterdir() if p.suffix in {".jpg", ".wav"}):
            raise ValueError("证据与原片不符，请重新提取")
    times = measured["pts"] + [measured["end"]]
    lines = []
    for i, (shot, span) in enumerate(zip(review["shots"], measured["shots"]), 1):
        start, stop = span["start"], span["stop"]
        if (set(shot) != set(FIELDS) | {"start", "events"} or type(shot["start"]) is not int
                or shot["start"] != start
                or not isinstance(shot["events"], list) or not shot["events"]):
            raise ValueError(f"镜{i}缺少实测动作或镜头不符")
        for field in FIELDS:
            phrase(shot[field], visual=field in {"initial", "action", "camera"},
                   literal=field in {"sound", "packaging", "overlay"})
        if not data["audio"] and shot["sound"] != "无音轨":
            raise ValueError("无音轨不能添加原声")
        previous = start - 1
        for event in shot["events"]:
            if not isinstance(event, dict) or set(event) != {"frame", "detail"}:
                raise ValueError("只记录动作帧和细节")
            frame = event["frame"]
            if type(frame) is not int or not previous < frame < stop:
                raise ValueError("动作帧越界或未按时间排序")
            phrase(event["detail"], visual=True)
            previous = frame
        parts = [shot[k] for k in ("camera", "initial", "action", "packaging", "handoff", "sound")
                 if shot[k].strip() not in ABSENT]
        lines.append(f"镜{i}（{times[start]:.6f}–{times[stop]:.6f}秒）" + "。".join(parts) + "。")
    with output.open("x", encoding="utf-8") as stream:
        stream.write("\n\n".join(lines) + "\n")


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("scan", "render"):
        command = commands.add_parser(name)
        command.add_argument("video", type=Path)
        command.add_argument("folder", type=Path)
        if name == "scan":
            command.add_argument("--threshold", type=float, default=0.3)
        else:
            command.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "scan":
            scan(args.video.resolve(), args.folder, args.threshold)
        else:
            render(args.video.resolve(), args.folder, args.output)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
