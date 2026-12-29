"""Parallel ranged download of the MinerU 3.4.5 pipeline models used by the default config."""
import hashlib, json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests

HOST = "https://huggingface.co"
REPO = "opendatalab/PDF-Extract-Kit-1.0"
HOME = Path("/data/wangjiayang/docpilot")
ROOT = HOME / "models" / "PDF-Extract-Kit-1.0"
PREFIXES = [
    "models/Layout/PP-DocLayoutV2/",
    "models/MFR/unimernet_hf_small_2503/",
    "models/TabRec/SlanetPlus/slanet-plus.onnx",
    "models/TabRec/UnetStructure/unet.onnx",
    "models/TabCls/paddle_table_cls/PP-LCNet_x1_0_table_cls.onnx",
    "models/OCR/paddleocr_torch/ch_PP-OCRv6_",
    "models/OCR/paddleocr_torch/seal_",
]
CHUNK = 8 * 1024 * 1024

info = requests.get(f"{HOST}/api/models/{REPO}", params={"blobs": "true"}, timeout=60).json()
rev = info["sha"]
files = [f for f in info["siblings"] if f["rfilename"].startswith(tuple(PREFIXES))]
print(len(files), "files,", sum(f["size"] for f in files) // 2**20, "MiB", flush=True)

def get(url, start, end, fd):
    for attempt in range(12):
        try:
            r = requests.get(url, headers={"Range": f"bytes={start}-{end}"}, timeout=(20, 60))
            r.raise_for_status()
            data = r.content
            if r.status_code == 200:
                data = data[start:end + 1]
            if len(data) != end - start + 1:
                raise IOError(f"short read {len(data)}")
            os.pwrite(fd, data, start)
            return
        except Exception as e:
            err = e
            time.sleep(min(30, 2 * attempt))
    raise RuntimeError(f"{url}: {err}")

def digest(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()

with ThreadPoolExecutor(24) as pool:
    jobs = []
    for f in files:
        dst = ROOT / f["rfilename"]
        if dst.exists() and dst.stat().st_size == f["size"]:
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_name(dst.name + ".part")
        fd = os.open(tmp, os.O_RDWR | os.O_CREAT | os.O_TRUNC)
        url = f"{HOST}/{REPO}/resolve/{rev}/{f['rfilename']}"
        futs = [pool.submit(get, url, s, min(s + CHUNK, f["size"]) - 1, fd) for s in range(0, f["size"], CHUNK)]
        jobs.append((f, dst, tmp, fd, futs))
    for f, dst, tmp, fd, futs in jobs:
        for x in futs:
            x.result()
        os.close(fd)
        if f.get("lfs") and digest(tmp) != f["lfs"]["sha256"]:
            sys.exit(f"checksum mismatch {tmp}")
        tmp.rename(dst)
        print("ok", f["rfilename"], flush=True)

(HOME / "mineru.json").write_text(json.dumps({
    "models-dir": {"pipeline": str(ROOT), "vlm": ""},
    "config_version": "1.3.2",
}, indent=2))
print("done")
