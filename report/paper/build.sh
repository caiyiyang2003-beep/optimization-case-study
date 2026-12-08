#!/bin/sh
# Build the paper: paper.md -> paper.html -> paper.pdf (Chrome) and paper.docx (pandoc).
#   sh report/paper/build.sh
cd "$(dirname "$0")"
pandoc paper.md -s --css paper.css --self-contained --mathml --metadata lang=en -o paper.html
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --disable-gpu \
  --no-pdf-header-footer --print-to-pdf=paper.pdf "file://$(pwd)/paper.html" 2>/dev/null
pandoc paper.md --resource-path=. --reference-doc=reference.docx -o paper.docx
echo "written report/paper/paper.pdf, paper.docx"
