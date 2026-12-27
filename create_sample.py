from pathlib import Path
from reportlab.pdfgen import canvas

output = Path("data/employee_handbook.pdf")
output.parent.mkdir(exist_ok=True)

pages = {
    "Leave Policy": [
        "Employees receive 18 annual leave days.",
        "Employees receive 10 sick leave days.",
        "Leave requests require manager approval."
    ],
    "Work Policy": [
        "Office hours are 9 AM to 6 PM.",
        "Employees may work remotely twice a week."
    ],
    "IT Support": [
        "Report technical issues to the IT helpdesk.",
        "Password resets require identity verification."
    ]
}

pdf = canvas.Canvas(str(output))
for title, lines in pages.items():
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(50, 780, title)
    pdf.setFont("Helvetica", 12)
    for i, line in enumerate(lines):
        pdf.drawString(50, 740 - i * 25, line)
    pdf.showPage()

pdf.save()
print(f"Created: {output}")