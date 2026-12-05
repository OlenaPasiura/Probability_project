#!/bin/sh
# Build report.pdf from report.md: pandoc -> docx (ref.docx styles) -> keep tables whole -> LibreOffice PDF
set -e
cd "$(dirname "$0")"
pandoc report.md --reference-doc=ref.docx -o report.docx
python3 fix_docx.py report.docx
soffice --headless --convert-to pdf report.docx >/dev/null 2>&1
cp report.pdf /home/vlad/babilka/project/report_draft.pdf
echo "OK: report_draft.pdf updated"
