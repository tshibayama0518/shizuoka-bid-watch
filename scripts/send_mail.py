"""daily_mail.py が作った mail_title.txt / mail_body.md を Gmail(SMTP)で送る。

環境変数:
  MAIL_USERNAME  送信元の Gmail アドレス
  MAIL_PASSWORD  そのアカウントのアプリパスワード(16文字)
  MAIL_TO        宛先(カンマ区切りで複数可)
成功で終了コード0、失敗で1(ワークフロー側で GitHub Issue のメールに切り替える)。
"""
import os
import re
import smtplib
import sys
from email.message import EmailMessage
from email.utils import formataddr

user = os.environ.get("MAIL_USERNAME", "").strip()
password = os.environ.get("MAIL_PASSWORD", "").replace(" ", "").strip()
to = [a.strip() for a in re.split(r"[,\s;]+", os.environ.get("MAIL_TO", "")) if a.strip()]
if not (user and password and to):
    print("MAIL_USERNAME / MAIL_PASSWORD / MAIL_TO のどれかが未設定です")
    sys.exit(1)

title = open("mail_title.txt", encoding="utf-8").read().strip()
body = open("mail_body.md", encoding="utf-8").read()
# Markdown の見出し・太字をメール向けの記号に置き換える
body = re.sub(r"^## (.+)$", r"━━ \1 ━━", body, flags=re.M)
body = re.sub(r"^### (.+)$", r"■ \1", body, flags=re.M)
body = body.replace("**", "")

msg = EmailMessage()
msg["Subject"] = title
msg["From"] = formataddr(("入札ラボ", user))
msg["To"] = ", ".join(to)
msg.set_content(body)

try:
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=60) as smtp:
        smtp.login(user, password)
        smtp.send_message(msg)
except Exception as e:  # noqa: BLE001
    print(f"Gmail での送信に失敗しました: {type(e).__name__}: {e}")
    sys.exit(1)
print(f"メールを送信しました（{len(to)}件の宛先）: {title}")
