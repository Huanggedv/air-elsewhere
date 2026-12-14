from pathlib import Path
import json
import subprocess

dest = Path("outputs/Air_Elsewhere_Video_Pack/MOV")
expected = [("01", 564, 10), ("02", 576, 20), ("03", 708, 7.4), ("04", 144, 2), ("05", 144, 2)]
for prefix, count, t in expected:
    video, = dest.glob(prefix + "-*.mov")
    info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(video)]))
    stream, = info["streams"]
    assert stream["codec_name"] == "prores" and stream["profile"] == "4444"
    assert stream["pix_fmt"].startswith("yuva444")
    assert (stream["width"], stream["height"],stream["r_frame_rate"], int(stream["nb_frames"])) == (3840, 2160, "24/1", count)
    alpha = subprocess.check_output([
        "ffmpeg", "-v", "error", "-ss", str(t), "-i", str(video),
        "-vf", "alphaextract,format=gray", "-frames:v", "1", "-f", "rawvideo", "-"
    ])
    assert len(alpha) == 3840 * 2160 and alpha[0] == 0 and max(alpha) == 255 and any(0 < p < 255 for p in alpha)
    if prefix in {"04","05"}:
        assert alpha[500 * 3840 + 300] == 255 and alpha[500 * 3840 + 2100] == 255
        assert alpha[500 * 3840 + 1920] == 0
    print(video.name, count, "frames, verified alpha, picture only")
