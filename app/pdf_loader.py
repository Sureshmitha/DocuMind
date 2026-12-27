from pathlib import Path
from pypdf import PdfReader


def load_pdf(file_path):
    reader = PdfReader(file_path)
    documents = []

    for number, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            documents.append({
                "source": Path(file_path).name,
                "page": number,
                "text": text
            })

    return documents


if __name__ == "__main__":
    documents = load_pdf("data/employee_handbook.pdf")
    for doc in documents:
        print(f"\nPage {doc['page']}")
        print(doc['text'])