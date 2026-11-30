"""毎朝のまとめを GitHub Issue の本文にする（Issue 作成で GitHub から持ち主にメールが届く）。

新着がない日も「新着なし（募集中◯件）」として毎日1通作る。
内容: 新着案件 / 締切が近い案件（config.json の remindDays 日前）/ 今日記録した落札・選定結果 / 収集エラー / 募集中の案件一覧
mail_title.txt / mail_body.md を書き出し、新着件数を標準出力に出す。
"""
import json
import os
import sys
from datetime import date, datetime, timedelta, timezone

SITE = "https://tshibayama0518.github.io/shizuoka-bid-watch/"

now = datetime.now(timezone(timedelta(hours=9)))
today = now.strftime("%Y-%m-%d")
data_path = sys.argv[1] if len(sys.argv) > 1 else "docs/data.json"
docs = os.path.dirname(data_path) or "."
root = os.path.dirname(os.path.abspath(docs))


def load(path, default):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


data = load(data_path, {"items": [], "errors": []})
config = load(os.path.join(root, "config.json"), {})
results = load(os.path.join(docs, "results.json"), {}).get("results") or []

remind_dates = {(now.date() + timedelta(days=int(d))).isoformat() for d in config.get("remindDays", [3, 1])}

opened = [it for it in data.get("items", []) if it.get("tags") and not it.get("closed")]
opened.sort(key=lambda it: (not it.get("deadline"), it.get("deadline") or "", it.get("title", "")))
new = [it for it in opened if it.get("firstSeen") == today]
remind = [it for it in opened if it.get("deadline") in remind_dates and it.get("firstSeen") != today]
res_today = [r for r in results if r.get("recordedAt") == today]
errors = data.get("errors") or []
others = [it for it in opened if it.get("firstSeen") != today]


def item_lines(it, prefix=""):
    org = it.get("org") or ""
    city = it.get("city") or ""
    if city and city not in org:
        org = f"{org}（{city}）"
    out = [f"### {prefix}{it['title']}", f"- 発注元：{org}", f"- 締切：{it.get('deadline') or '資料で確認'}"]
    budget = it.get("budget")
    if isinstance(budget, (int, float)) and budget > 0:
        out.append(f"- 予算：{int(budget):,}円")
    out.append(f"- 分野：{' / '.join(it['tags'])}")
    out.append(f"- {it['url']}")
    out.append("")
    return out


lines = [f"入札ラボ 今朝のまとめです（{today}）", "", f"一覧はこちら：{SITE}", ""]

lines.append(f"## 新着案件 {len(new)}件")
lines.append("")
if new:
    for it in new:
        lines += item_lines(it)
else:
    lines += ["今朝の新着はありません。", ""]

if remind:
    lines += [f"## 締切が近い案件 {len(remind)}件", ""]
    for it in remind:
        n = (date.fromisoformat(it["deadline"]) - now.date()).days
        lines += item_lines(it, f"あと{n}日：")

if res_today:
    lines += [f"## 落札・選定結果を記録 {len(res_today)}件", ""]
    for r in res_today:
        lines.append(f"- **{r.get('title', '')}**（{r.get('org', '')}）→ {r.get('winner', '')}" + (f"　{r['amount']}" if r.get("amount") else ""))
        lines.append(f"  {r.get('url', '')}")
    lines.append("")

if errors:
    lines += [f"## 収集エラー {len(errors)}件", ""]
    lines += [f"- {e}" for e in errors]
    lines.append("")

lines += [f"## 募集中の案件（締切の近い順） {len(others)}件", ""]
if others:
    for it in others:
        lines += item_lines(it)
else:
    lines += ["ありません。", ""]

lines.append("※締切は公告文から自動で読み取った目安です。必ず原文で日程・参加資格を確認してください。")
lines.append("※入札ラボの毎朝の自動通知です。")

parts = []
if new:
    parts.append(f"新着{len(new)}件")
if remind:
    parts.append(f"締切間近{len(remind)}件")
if res_today:
    parts.append(f"結果{len(res_today)}件")
if errors:
    parts.append(f"エラー{len(errors)}件")
summary = "・".join(parts) if parts else f"新着なし（募集中{len(opened)}件）"

with open("mail_title.txt", "w", encoding="utf-8") as f:
    f.write(f"【入札ラボ】{summary}（{today}）")
with open("mail_body.md", "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")

print(len(new))
