"""Made-up invoices. No real business or person. Run: python samples/make_samples.py"""

from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

HERE = Path(__file__).parent

SAMPLES = {
    # clean: goes straight through
    "01_clean.pdf": ("Sharma Stationers", "SS-1001", "2026-11-03", "2026-12-03",
                     [("A4 paper, 10 reams", "2500.00"), ("Printer ink", "1800.00")],
                     "774.00", "5074.00"),
    # total is wrong on the invoice itself
    "02_wrong_total.pdf": ("City Electricals", "CE-559", "2026-11-10", "2026-11-25",
                           [("LED panels", "4000.00"), ("Fitting charge", "500.00")],
                           "810.00", "5810.00"),
    # vendor not in vendors.txt
    "03_new_vendor.pdf": ("Verma Traders", "VT-77", "2026-11-18", "2026-12-18",
                          [("Packing boxes", "1200.00")], "216.00", "1416.00"),
    # same invoice as 01, sent again as a slightly different file
    "04_duplicate.pdf": ("Sharma Stationers", "SS-1001", "2026-11-03", "2026-12-03",
                         [("A4 paper, 10 reams", "2500.00"), ("Printer ink", "1800.00")],
                         "774.00", "5074.00"),
}


def make(name, vendor, number, day, due, items, tax, total):
    lines = [f"Vendor: {vendor}", f"Invoice No: {number}", f"Invoice Date: {day}",
             f"Due Date: {due}", *[f"Item: {d} | {a}" for d, a in items],
             f"Tax: {tax}", f"Total: {total}", f"(sample file {name})"]
    page = canvas.Canvas(str(HERE / name), pagesize=A4)
    page.setFont("Helvetica-Bold", 16)
    page.drawString(60, 780, "TAX INVOICE (SAMPLE)")
    page.setFont("Helvetica", 12)
    for i, line in enumerate(lines):
        page.drawString(60, 740 - i * 22, line)
    page.save()


if __name__ == "__main__":
    for filename, fields in SAMPLES.items():
        make(filename, *fields)
    print(f"wrote {len(SAMPLES)} sample invoices to {HERE}")
