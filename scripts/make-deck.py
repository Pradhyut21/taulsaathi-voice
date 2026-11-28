"""Render the selectable-text TaulSaathi pitch deck."""
from pathlib import Path
from PIL import Image
from reportlab.lib.colors import HexColor, white
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "pitch-deck.pdf"
W, H = 960, 540
INK = HexColor("#102E27")
GREEN = HexColor("#176B50")
DARK = HexColor("#1A493A")
MUTED = HexColor("#49675B")
LIGHT = HexColor("#F4F8F4")
PALE = HexColor("#E4F0E6")
MINT = HexColor("#BDE9C4")
BORDER = HexColor("#CFE3D4")
doc = Canvas(str(OUT), pagesize=(W, H), pageCompression=1)

doc.setTitle("TaulSaathi Voice | Hackathon pitch")
doc.setAuthor("TaulSaathi Voice")
doc.setSubject("Livelihoods and Small Business")


def box(x, y, width, height, fill, line=None):
    doc.setFillColor(fill)
    doc.setStrokeColor(line or fill)
    doc.roundRect(x, y, width, height, 15, fill=1, stroke=bool(line))


def text(x, y, value, size, color=INK, bold=False):
    doc.setFillColor(color)
    doc.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    doc.drawString(x, y, value)


def wrap(x, y, value, max_width, *, size=19, lead=26, color=MUTED):
    words = value.split()
    line = ""
    for word in words:
        trial = (line + " " + word).strip()
        if line and doc.stringWidth(trial, "Helvetica", size) > max_width:
            text(x, y, line, size, color)
            y -= lead
            line = word
        else:
            line = trial
    if line:
        text(x, y, line, size, color)
    return y - lead


def mark(x, y, background=MINT):
    box(x, y, 40, 40, background)
    doc.setStrokeColor(INK)
    doc.setLineWidth(2.4)
    for i, height in enumerate((9, 15, 23, 14, 7)):
        doc.line(x + 10 + i * 5, y + 20 - height / 2, x + 10 + i * 5, y + 20 + height / 2)


def page(title, subtitle, *, dark=False):
    doc.setFillColor(INK if dark else LIGHT)
    doc.rect(0, 0, W, H, fill=1, stroke=0)
    mark(59, 462)
    text(112, 477, "TaulSaathi Voice", 15, MINT if dark else GREEN, True)
    text(59, 391, title, 46, white if dark else INK, True)
    wrap(61, 350, subtitle, 810, size=19, color=MINT if dark else MUTED)


def cards(items, *, top=301, height=219, dark=False):
    width = (842 - 17 * (len(items) - 1)) / len(items)
    for index, (header, copy) in enumerate(items):
        x = 59 + index * (width + 17)
        box(x, top - height, width, height, DARK if dark else white, None if dark else BORDER)
        text(x + 17, top - 42, header, 23, MINT if dark else GREEN, True)
        wrap(x + 17, top - 77, copy, width - 34, size=17, lead=24, color=white if dark else MUTED)


def link(x, y, label, url):
    text(x, y, label, 12, GREEN, True)
    extent = doc.stringWidth(label, "Helvetica-Bold", 12)
    doc.linkURL(url, (x, y - 3, x + extent, y + 13), relative=0)


def screenshot(name, x, y, width, height, region=None):
    path = ROOT / "docs" / "screenshots" / name
    if not path.is_file():
        return False
    if region:
        with Image.open(path) as original:
            img = ImageReader(original.crop(region))
    else:
        img = ImageReader(path)
    iw, ih = img.getSize()
    ratio = min(width / iw, height / ih)
    doc.drawImage(img, x, y + height - ih * ratio, width=iw * ratio, height=ih * ratio, mask="auto")
    return True


doc.setFillColor(INK)
doc.rect(0, 0, W, H, fill=1, stroke=0)
mark(60, 439)
text(116, 453, "LIVELIHOODS AND SMALL BUSINESS", 14, MINT, True)
text(56, 322, "TaulSaathi Voice", 75, white, True)
text(61, 264, "Every Kilo Heard. Every Rupee Confirmed.", 25, MINT, True)
wrap(61, 201, "A voice-first way for scrap collectors and dealers to verify weights, rates and totals, then issue a receipt.", 595, size=22, lead=31, color=white)
doc.setStrokeColor(DARK)
doc.setLineWidth(2)
for radius in (52, 78, 104):
    doc.circle(795, 175, radius, fill=0, stroke=1)
mark(775, 155)
doc.showPage()

page("One misheard rate changes the deal", "Scrap weights and prices are negotiated aloud throughout the working day.")
cards([
    ("INR 15 or INR 50", "A misheard rate can change the payment by hundreds of rupees. The risk grows on a noisy street or beside a busy scale."),
    ("Container weight", "A bag or bin has weight of its own. If its weight is forgotten, the total is calculated on too many kilos."),
    ("Occupied hands", "Collectors and dealers often have dusty or occupied hands and may speak across two languages in one deal."),
])
doc.showPage()

page("Speak the deal. Hear it back.", "One phone captures each reply and shows the values behind the total.", dark=True)
cards([
    ("Speak", "Say the material, gross weight, container weight and rate. If some values are missing, the assistant asks for them."),
    ("Review", "Hear every number. Correct a field by voice to make a new revision and hear the new amount."),
    ("Confirm", "Say a standalone confirmation for the latest readback. The app creates an auditable receipt."),
], dark=True)
doc.showPage()

page("Start with Bengaluru scrap shops", "The first users are collectors and dealers who repeatedly negotiate weight-based transactions.")
cards([
    ("4 million", "Estimated people in India's broader informal recycling ecosystem, including pickers, kabadiwalas, aggregators and dealers. The app's reachable segment is narrower."),
    ("30 users", "Proposed four-week pilot. A 500 to 1,000 user expansion is conditional on results and access."),
], height=212)
link(60, 48, "Source: GRID-Arendal and International Alliance of Waste Pickers, India case study (2024)",
     "https://wastepickersinternational.org/document/organising-and-integrating-the-informal-recycling-sector-in-the-solid-waste-management-sector-india/")
doc.showPage()

page("One rate correction, two revisions", "Paper, 25 kg gross, 2 kg container. The same 23 kg net is used at both rates.")
box(59, 76, 312, 223, white, BORDER)
text(78, 258, "Revision 1", 18, MUTED)
text(78, 225, "INR 460.00", 34, GREEN, True)
text(78, 194, "23 kg × INR 20 per kg", 15, MUTED)
text(78, 158, "Revision 2 · confirmed", 18, MUTED)
text(78, 121, "INR 414.00", 34, GREEN, True)
if screenshot("receipt.png", 398, 62, 498, 237, region=(281, 151, 1271, 630)):
    text(398, 51, "Actual app run using recorded synthetic speech.", 11, MUTED)
else:
    wrap(398, 257, "The backend protects the confirmed revision and includes both prices in the receipt history.", 390)
doc.showPage()

page("Local voice, deterministic money", "Replace speech providers as needed. The calculation, approval rules and records stay in the backend.")
cards([
    ("Recognition", "faster-whisper runs locally on CPU. Vosk can check available Hindi and Indian English number candidates."),
    ("Readback", "eSpeak NG speaks Kannada, Hindi and English. An installed local browser voice is an alternative."),
    ("Continuity", "If a model is missing or becomes unavailable, the app starts with its guided demo, manual input and existing SQLite receipts."),
])
doc.showPage()

page("Measure the proposed four-week pilot", "Recruit 30 collectors and small recycling dealers through shops, worker groups and collection centres.")
cards([
    ("≥95% accurate", "Compare receipts against an independent record of the agreed weights and rate."),
    ("≥30% faster", "Compare recording time with a baseline using the workers' existing process."),
    ("≥80% / ≥60%", "Target at least 80% voice completion and 60% voluntary use in the final week."),
])
text(59, 48, "Targets for a proposed pilot. Expansion depends on measured outcomes.", 13, MUTED)
doc.showPage()

page("The main risk is misheard numbers", "Accents, code-switching and shop noise can distort weights and prices.", dark=True)
cards([
    ("Ask again", "If an affected value is unclear, repeat that field. If two readings conflict, ask which one was spoken."),
    ("Read back", "Read every value before confirmation. A correction creates a new revision and clears the previous approval."),
    ("Next step", "Evaluate native speakers in real shops, improve Kannada field accuracy and measure the pilot before expanding."),
], dark=True)
doc.showPage()
doc.save()

