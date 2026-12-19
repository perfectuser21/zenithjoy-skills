"""Render approved pairs from uniform, loudness-normalized MP4 clips."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def render(groups, source, output, first):
    output.mkdir(parents=True, exist_ok=False)
    receipts = []
    with tempfile.TemporaryDirectory(dir=output) as scratch:
        root = Path(scratch)
        for group in groups:
            pair = group["pair"]
            a, b = [x["clips"] for x in pair]
            if len(a) != len(b) or [i+1 for i in range(len(a)) if a[i]!=b[i]] != [group["position"]]:
                raise ValueError("对照位不符")
            for item in pair:
                files = []
                for i, key in enumerate(item["clips"]):
                    if not re.fullmatch(r"[A-Za-z0-9_-]+", key):
                        raise ValueError("非法原片编号")
                    clip = (source / (key+".mp4")).resolve(strict=True)
                    if clip.parent != source.resolve():
                        raise ValueError("原片路径越界")
                    link = root / f"clip{i}.mp4"
                    link.unlink(missing_ok=True)
                    link.symlink_to(clip)
                    files.append(f"file '{link.name}'\n")
                listing = root / "list.txt"
                listing.write_text("".join(files))
                dest = root / f"{first+len(receipts):03d}.mp4"
                subprocess.run(["ffmpeg","-nostdin","-v","error","-xerror","-f","concat",
                                "-safe","1","-i",str(listing),"-map","0:v:0","-map","0:a:0",
                                "-c:v","copy","-af","aresample=48000:async=1:first_pts=0",
                                "-c:a","aac","-b:a","144k","-movflags","+faststart",str(dest)],check=True)
                streams = json.loads(subprocess.check_output(
                    ["ffprobe","-v","error","-show_streams","-of","json",str(dest)]))["streams"]
                video, audio = streams
                duration = float(video["duration"])
                check = subprocess.run(["ffmpeg","-nostdin","-xerror","-i",str(dest),"-af",
                                        "loudnorm=I=-16:TP=-1.5:LRA=8:print_format=json",
                                        "-f","null","-"],capture_output=True,text=True,check=True)
                stats = json.JSONDecoder().raw_decode(check.stderr[check.stderr.rindex("{"):])[0]
                level, peak = float(stats["input_i"]), float(stats["input_tp"])
                if not (duration>0 and abs(duration-float(audio["duration"]))<0.15
                        and -18<level<-14 and peak<0):
                    raise ValueError(f"{dest.name} 音画时长或响度异常")
                digest = hashlib.sha256(dest.read_bytes()).hexdigest()
                if any(r["sha256"]==digest for r in receipts):
                    raise ValueError("重复成片")
                receipts.append(dict(item, file=dest.name, position=group["position"],
                                     duration=duration, lufs=level, peak=peak, sha256=digest))
        for record in receipts:
            (root / record["file"]).rename(output / record["file"])
        (output/"manifest.json").write_text(json.dumps(receipts,ensure_ascii=False,indent=2))


if __name__ == "__main__":
    render(json.load(sys.stdin),Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]))
