import csv
from datetime import datetime, timedelta, timezone
from io import BytesIO, StringIO
from pathlib import Path

from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from .money import show_value

IST = timezone(timedelta(hours=5, minutes=30))


def pdf(receipt: dict) -> bytes:
    values, calc = receipt["values"], receipt["calculation"]
    target = BytesIO()
    doc = Canvas(target, pagesize=(420, 570))
    doc.setTitle("TaulSaathi receipt " + receipt["id"][:8])
    font = "Helvetica"
    for candidate in (Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"), Path("C:/Windows/Fonts/arial.ttf")):
        if candidate.is_file():
            pdfmetrics.registerFont(TTFont("Receipt", str(candidate)))
            font = "Receipt"
            break
    green = colors.HexColor("#102e27")
    doc.setFillColor(green)
    doc.rect(0, 460, 420, 110, fill=1, stroke=0)
    doc.setFillColor(colors.white)
    doc.setFont(font, 24)
    doc.drawString(28, 520, "TaulSaathi Voice")
    doc.setFont(font, 11)
    doc.drawString(28, 489, "Confirmed transaction" if receipt["mode"] != "demo" else "Simulated demo receipt")
    doc.setFillColor(green)
    doc.setFont(font, 11)
    doc.drawString(28, 431, f"Receipt {receipt['id'][:12]}  •  Revision {receipt['confirmed_revision']}")
    time = datetime.fromisoformat(receipt["confirmed_at"]).astimezone(IST)
    doc.drawString(28, 408, time.strftime("%d %b %Y, %I:%M %p IST") + f"  •  {receipt['locale'].upper()}")
    whole, fraction = divmod(int(calc["total_paise"]), 100)
    rows = [
        ("Material", values["material"].title()), ("Gross weight", show_value("gross", int(values["gross"])) + " kg"),
        ("Container weight", show_value("tare", int(values["tare"])) + " kg"),
        ("Net weight", show_value("net", int(calc["net_g"])) + " kg"),
        ("Rate", "INR " + show_value("rate", int(values["rate"])) + " / kg"),
        ("Total", f"INR {whole}.{fraction:02d}"),
    ]
    for i, (label, value) in enumerate(rows):
        y = 367 - i * 28
        doc.setFont(font, 12 if label != "Total" else 16)
        doc.drawString(28, y, label)
        doc.drawRightString(392, y, value)
        doc.setStrokeColor(colors.HexColor("#d6e0d9"))
        doc.line(28, y - 10, 392, y - 10)
    doc.setFont(font, 11)
    doc.drawString(28, 179, "Revision history")
    for index, revision in enumerate(receipt["history"][-4:]):
        total = revision["calculation"].get("total_paise")
        amount = ("INR " + show_value("total_paise", int(total))) if total is not None else "Incomplete"
        fields = ", ".join(revision["changes"].keys())
        doc.setFont(font, 9)
        doc.drawString(28, 158 - index * 16, f"Revision {revision['number']}  •  {fields}: {amount}")
    doc.setFont(font, 8)
    doc.drawString(28, 75, "Record of an agreed transaction. No payment or GST invoice is issued.")
    doc.drawString(28, 57, "SHA-256 content integrity check")
    doc.drawString(28, 44, receipt["receipt_hash"])
    doc.save()
    return target.getvalue()


def csv_text(rows: list[dict]) -> str:
    target = StringIO(newline="")
    writer = csv.writer(target)
    writer.writerow(["receipt_id", "material", "gross_kg", "tare_kg", "net_kg", "rate_inr_per_kg",
                     "total_inr", "confirmed_at", "locale", "revision"])
    for tx in rows:
        d, c = tx["values"], tx["calculation"]
        writer.writerow([tx["id"], d["material"], show_value("gross", d["gross"]), show_value("tare", d["tare"]),
                         show_value("net", c["net_g"]), show_value("rate", d["rate"]),
                         show_value("total_paise", c["total_paise"]), tx["confirmed_at"], tx["locale"],
                         tx["confirmed_revision"]])
    return target.getvalue()

