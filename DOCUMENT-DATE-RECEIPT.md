# A date is not interchangeable with another date

A document may contain a correct invoice date and a correct delivery
date but an incorrect imported metadata value. This read-only receipt
checks one explicitly selected literal label against its original
extracted-text occurrence and the recorded metadata date.

The small native experiment created nine invented PDFs with ReportLab
4.4.10. Poppler pdftotext 25.03.0 and pypdf 6.21.4 independently
extracted the actual PDF text (18 comparisons). The receipt matched
all 18 predeclared outcomes: matching label, wrong delivered date,
absent label, repeated/ambiguous candidate, or invalid calendar date.
All source PDF bytes remained unchanged. It is not full OCR or
production document-management testing.

```sh
pdftotext my-document.pdf extracted.txt
python -S -B document_date_receipt.py extracted.txt --label Rechnungsdatum --observed-date 2026-10-31
```

The tool requires the caller to choose the exact label. It only
accepts a label at the beginning of a line followed by a colon.
It uses the [German date candidate scanner](GERMAN-DATE-CANDIDATES.md)
to identify a full day, named month and year on that line. It returns
the original text hash, source codepoint offsets and date candidates
rather than reprinting the whole text. Absent or ambiguous evidence
is not silently replaced with today's date or a different field.
No metadata or PDF files are modified. This is a verification of the
extracted text supplied, not proof that OCR correctly interpreted the
actual printed page, or advice about invoice/legal dates.

[Actual PDF comparison outcomes](document-date-pdf-observed.json).
Replay with local pdftotext, reportlab==4.4.10 and pypdf==6.21.4:
`python document_date_pdf_native.py`.
