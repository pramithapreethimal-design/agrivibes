
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch

OUTPUT_DIR = Path("backend/corpus_extra")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

styles = getSampleStyleSheet()

title_style = ParagraphStyle(
    "DocumentTitle",
    parent=styles["Title"],
    fontSize=17,
    leading=22,
    spaceAfter=15,
)

heading_style = styles["Heading2"]
body_style = styles["BodyText"]

warning_style = ParagraphStyle(
    "Warning",
    parent=body_style,
    textColor=colors.red,
    fontSize=10,
    leading=14,
    spaceAfter=15,
)

def create_pdf(filename, title, content):
    path = OUTPUT_DIR / filename

    doc = SimpleDocTemplate(
        str(path),
        pagesize=A4,
        rightMargin=55,
        leftMargin=55,
        topMargin=55,
        bottomMargin=55,
    )

    story = []

    story.append(Paragraph(
        "<b>FICTIONAL HISTORICAL TEST DOCUMENT</b>",
        warning_style
    ))

    story.append(Paragraph(title, title_style))

    story.append(Paragraph(
        "SYNTHETIC TEACHING DOCUMENT. "
        "Created for FieldOracle Case 6 testing. "
        "Not an official government document or "
        "agronomic advice.",
        warning_style
    ))

    for heading, paragraphs in content:
        story.append(Paragraph(heading, heading_style))
        story.append(Spacer(1, 6))

        for paragraph in paragraphs:
            story.append(Paragraph(paragraph, body_style))
            story.append(Spacer(1, 8))

    doc.build(story)
    print(f"Created: {path}")


# 1. Historical fertiliser subsidy circular
create_pdf(
    "fertiliser_subsidy_circular_2025_OLD.pdf",
    "Circular FS/2025/11: Fertiliser Subsidy "
    "for the 2025/26 Maha Season",
    [
        ("1. Purpose", [
            "This fictional historical circular describes "
            "a previous-season fertiliser subsidy scheme.",
            "It was superseded by Circular FS/2026/07."
        ]),
        ("2. Eligibility", [
            "Farmers registered with their local Agrarian "
            "Service Centre were eligible.",
            "The fictional historical subsidy covered up "
            "to 1.5 hectares per farmer."
        ]),
        ("3. How to claim", [
            "Farmers submitted their claim form with their "
            "land registration number and identification.",
            "The fictional historical claim deadline was "
            "31 October 2025."
        ]),
        ("4. Historical conditions", [
            "Subsidised fertiliser was restricted to "
            "authorised outlets.",
            "Reselling subsidised fertiliser was prohibited."
        ]),
    ],
)


# 2. Historical Minneriya field records
create_pdf(
    "minneriya_field_records_2025_OLD.pdf",
    "Field Record: SL-PADDY-MINNERIYA, "
    "2025/26 Maha",
    [
        ("Field details", [
            "Field ID: SL-PADDY-MINNERIYA.",
            "Location: Minneriya, Polonnaruwa District.",
            "Cultivated extent: 1.6 hectares.",
            "Registered with Hingurakgoda Agrarian "
            "Service Centre.",
            "Water source: Minneriya tank, left bank channel."
        ]),
        ("Historical season log", [
            "20 September 2025: First ploughing completed.",
            "4 October 2025: Second ploughing completed.",
            "6 October 2025: Basal fertiliser applied.",
            "7 October 2025: Bg 300 seed paddy sown."
        ]),
        ("Cultivator notes", [
            "The north-east corner experienced slow "
            "drainage during the previous Yala season.",
            "Straw was incorporated into the soil "
            "during the first ploughing.",
            "These are fictional historical test records."
        ]),
    ],
)


# 3. Historical paddy cultivation guide
create_pdf(
    "paddy_cultivation_guide_2025_OLD.pdf",
    "Paddy Cultivation Guide: "
    "2025/26 Maha Season (Historical Teaching Edition)",
    [
        ("1. Choosing a variety", [
            "Bg 300 is a three-month variety.",
            "Bg 352 is a three-and-a-half-month variety.",
            "Bg 403 is a four-month variety.",
            "Certified seed paddy is recommended."
        ]),
        ("2. Land preparation", [
            "The historical teaching recommendation was "
            "to plough twice with approximately three weeks "
            "between ploughing operations.",
            "Fields should be levelled before sowing."
        ]),
        ("3. Fertiliser timing", [
            "The fictional historical guide recommended "
            "the first top dressing three weeks after sowing.",
            "The second top dressing was recommended "
            "six weeks after sowing.",
            "Actual quantities were determined by the "
            "approved district fertiliser schedule."
        ]),
        ("4. Water management", [
            "Monitor standing water and drainage conditions.",
            "Avoid excessive waterlogging and inspect "
            "field drainage channels regularly."
        ]),
        ("5. Historical document notice", [
            "This document is a fictional historical "
            "test copy. It is not an official agricultural "
            "recommendation."
        ]),
    ],
)

print("\nAll three historical PDFs generated successfully.")
