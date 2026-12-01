"""Create synthetic review samples (samples/sample_reviews.txt and .docx) for demos and tests."""
import zipfile
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "samples"

REVIEWS = """Dear authors, thank you for submitting your work to the conference. Unfortunately the program committee could not accept your paper. The reviews are below.

Reviewer 1
The idea is interesting but the dataset is too small to support the claims.
Please compare with at least two recent baselines.

Reviewer 2: The English needs improvement and the figures are hard to read.
The related work section is missing key papers from 2023.

Reviewer #3 - The method is sound. However, there is no statistical significance test and no ablation study.

Meta-Reviewer
Rejected. Major concerns: small dataset, missing baselines, no ablation.
"""


def make_docx(path: Path, text: str) -> None:
    paragraphs = "".join(
        f"<w:p><w:r><w:t xml:space=\"preserve\">{line}</w:t></w:r></w:p>" for line in text.split("\n"))
    document = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                f"<w:body>{paragraphs}</w:body></w:document>")
    content_types = ('<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                     '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                     '<Default Extension="xml" ContentType="application/xml"/>'
                     '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("word/document.xml", document)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    (OUT / "sample_reviews.txt").write_text(REVIEWS, encoding="utf-8")
    make_docx(OUT / "sample_reviews.docx", REVIEWS)
    print("wrote sample_reviews.txt and sample_reviews.docx")
