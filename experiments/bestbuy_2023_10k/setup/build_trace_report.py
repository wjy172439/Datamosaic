"""Render a self-contained provenance report from saved DocPilot state files."""
import base64, csv, glob, html, io, json, re
from pathlib import Path
from PIL import Image, ImageDraw

D = Path("/data/wangjiayang/docpilot/runs")
OUT = D / "outputs/qwen3.7-plus/mmlongbench-doc"
SHOTS = D / "environment/mineru/MMLongBench-Doc/BESTBUY_2023_10K/BESTBUY_2023_10K/screenshots"
checks = {r["q_id"]: r for r in csv.DictReader(open(OUT / "bestbuy_summary.csv", encoding="utf-8-sig"))}
LABEL = {"exact": "一致", "equivalent": "一致（写法不同）", "near": "基本一致", "contains_answer": "包含标准答案",
         "incorrect": "错误", "no_answer": "未作答"}
e = lambda x: html.escape(str(x if x is not None else ""))

def uri(im, w=900):
    im = im.convert("RGB")
    if im.width > w:
        im = im.resize((w, int(im.height * w / im.width)))
    b = io.BytesIO(); im.save(b, "JPEG", quality=72)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()

def table(s):
    s = re.sub(r"</?(?!/?t(?:able|r|d|h)\b)[^>]*>", "", s)
    return re.sub(r"<(table|tr|td|th)\b([^>]*)>",
                  lambda m: "<" + m[1] + "".join(f' {a}="{v}"' for a, v in re.findall(r'(colspan|rowspan)="?(\d+)', m[2])) + ">", s)

def box(ev, W, H):
    c, p = ev["content"], ev["provenance"]
    if isinstance(c, dict) and c.get("bbox"):
        return [float(v) for v in c["bbox"]]  # focus crop: screenshot pixels
    if p.get("bbox"):  # MinerU content_list_v2: 0-1000 normalized
        x1, y1, x2, y2 = p["bbox"]
        return [x1 * W / 1000, y1 * H / 1000, x2 * W / 1000, y2 * H / 1000]

parts, index = [], []
for f in sorted(glob.glob(str(D / "logs/qwen3.7-plus/mmlongbench-doc/bestbuy_2023_10k/*.state.json"))):
    s = json.load(open(f)); q = str(s["run_request"]["q_id"]); ck = checks[q]
    ca = s.get("candidate_answer") or {}; evs = list(s["evidence_store"].values())
    pages = sorted({v["page"] for v in evs})
    st = LABEL[ck["manual_check"]]
    index.append(f'<tr><td><a href="#q{q}">{q}</a></td><td>{e(s["question"].strip())}</td><td>{e(ck["ground_truth"])}</td>'
                 f'<td>{e(ck["predicted_answer"][:60])}</td><td class="{ck["manual_check"]}">{st}</td><td>{e(ck["evidence_pages"])}</td><td>{e(pages)}</td></tr>')
    h = [f'<section id="q{q}"><h2>{q} <span class="{ck["manual_check"]}">{st}</span></h2><p><b>问题：</b>{e(s["question"])}</p>',
         f'<p><b>标准答案：</b>{e(ck["ground_truth"])}　<b>标注证据页：</b>{e(ck["evidence_pages"])}</p>',
         f'<p><b>DocPilot 答案：</b>{e(ca.get("answer") or "（无）")}</p><p><b>理由：</b>{e(ca.get("rationale") or "（无）")}</p>']
    v = s.get("verification")
    if v:
        h.append(f'<p><b>自检：</b>{"通过" if v.get("accepted") else "未通过"}。{e(v.get("summary"))}</p>')
    h.append("<h3>执行过程</h3><ol>")
    for step in s["history"]:
        a, o = step["action"], step["observation"]; pl = o.get("payload") or {}
        args = a.get("args") or {}
        tgt = args.get("pages") or ""
        reason = pl.get("reason") or "; ".join(d.get("reason", "") for d in pl.get("candidate_selection_decisions") or [])
        h.append(f'<li><b>{e(a["action_type"])}</b> {e(tgt)}<br>{e(o.get("message"))}'
                 + (f'<div class="m">{e(reason)}</div>' if reason else "")
                 + f'<details><summary>决策理由</summary>{e(a.get("intent"))}<pre>{e(json.dumps(args, ensure_ascii=False, indent=1))}</pre></details></li>')
    h.append("</ol><h3>证据来源</h3>")
    if not evs:
        h.append("<p>没有提取到任何证据。</p>")
    for pg in pages:
        im = Image.open(SHOTS / f"page{pg}.png").convert("RGB"); dr = ImageDraw.Draw(im); items = []
        for i, ev in enumerate(v for v in evs if v["page"] == pg):
            c = ev["content"]; b = box(ev, *im.size); tag = f"E{i+1}"
            if b:
                dr.rectangle(b, outline=(220, 0, 0), width=5); dr.rectangle([b[0], max(0, b[1]-30), b[0]+50, b[1]], fill=(220, 0, 0))
                dr.text((b[0]+6, max(0, b[1]-28)), tag, fill="white", font_size=24)
            if isinstance(c, str): body = f"<p>{e(c)}</p>"
            elif "html" in c: body = table(c["html"])
            elif c.get("zoom_path"): body = f'<img src="{uri(Image.open(c["zoom_path"]), 600)}">'
            else: body = "<p>整页截图</p>"
            items.append(f'<div class="ev"><b>{tag}</b> · {e(ev["modality"])} · <code>{e(ev["evidence_id"])}</code>{body}</div>')
        h.append(f'<details><summary>第 {pg} 页（{len(items)} 条证据）</summary><div class="row"><img src="{uri(im)}"><div>{"".join(items)}</div></div></details>')
    sv, ex = s["metadata"].get("last_solver"), s["metadata"].get("last_execute")
    if sv:
        h.append(f'<h3>计算过程</h3><p>{e(sv.get("summary"))}</p><details><summary>生成的代码</summary><pre>{e(sv.get("code"))}</pre></details>')
        if ex: h.append(f'<p><b>执行结果：</b>{e(ex.get("result"))} {e(ex.get("error"))}</p>')
    h.append(f'<p class="m">原始记录：{e(f)}</p></section>')
    parts.append("".join(h))

css = """body{font-family:sans-serif;max-width:1200px;margin:auto;padding:20px;line-height:1.5}table{border-collapse:collapse;font-size:13px}
td,th{border:1px solid #ccc;padding:3px 6px}section{border-top:3px solid #333;margin-top:30px}.row{display:flex;gap:16px;align-items:flex-start}
.row>img{width:45%;border:1px solid #999}.row>div{flex:1;overflow:auto}.ev{margin-bottom:14px}.ev img{max-width:100%}.m{color:#666;font-size:13px}
pre{white-space:pre-wrap;background:#f4f4f4;padding:8px}summary{cursor:pointer;margin:4px 0}.incorrect,.no_answer{color:#c00}.exact,.equivalent,.near,.contains_answer{color:#080}"""
head = "<tr><th>题号</th><th>问题</th><th>标准答案</th><th>DocPilot 答案</th><th>核对</th><th>标注证据页</th><th>实际证据页</th></tr>"
(OUT / "bestbuy_trace.html").write_text(f'<!doctype html><meta charset="utf-8"><title>DocPilot 溯源</title><style>{css}</style>'
    f'<h1>DocPilot + qwen3.7-plus：BESTBUY_2023_10K 溯源</h1><table>{head}{"".join(index)}</table>{"".join(parts)}', encoding="utf-8")
