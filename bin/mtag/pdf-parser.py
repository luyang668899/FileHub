#!/usr/bin/env python3

import json
import os
import sys
import tempfile
import subprocess


_ = r"""
PDF document content parser for copyparty

usage as global config:
    --mp3-plugins pdf=bin/mtag/pdf-parser.py

usage as a volflag (per-volume config):
    -v srv/docs:docs:r:rw,ed:c,mp3-plugins=pdf=bin/mtag/pdf-parser.py
                           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

    (share filesystem-path srv/docs as volume /docs,
     readable by everyone, read-write for user 'ed',
     using this parser for PDF files)

This parser extracts text content from PDF files and adds it to the search index,
allowing users to search for content within PDF documents.

Requirements:
- pdftotext (from poppler-utils package)
"""

# Check if pdftotext is available
try:
    subprocess.run(["pdftotext", "-v"], capture_output=True, check=True)
    HAS_PDFTOTEXT = True
except (subprocess.SubprocessError, FileNotFoundError):
    HAS_PDFTOTEXT = False
    print("pdftotext not found, PDF parsing will be disabled", file=sys.stderr)

def extract_pdf_text(pdf_path):
    """Extract text from PDF file using pdftotext"""
    if not HAS_PDFTOTEXT:
        return ""
    
    try:
        # Create temporary file for output
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as temp:
            temp_path = temp.name
        
        # Run pdftotext
        result = subprocess.run(
            ["pdftotext", "-layout", pdf_path, temp_path],
            capture_output=True,
            check=False
        )
        
        if result.returncode != 0:
            print(f"pdftotext failed: {result.stderr.decode()}", file=sys.stderr)
            return ""
        
        # Read the extracted text
        with open(temp_path, 'r', encoding='utf-8', errors='ignore') as f:
            text = f.read()
        
        # Clean up
        os.unlink(temp_path)
        
        return text
    except Exception as e:
        print(f"Error extracting PDF text: {e}", file=sys.stderr)
        return ""

def main():
    # Read input from copyparty
    inf = json.loads(sys.argv[1])
    fpath = inf.get("path", "")
    fname = inf.get("name", "")
    
    # Check if it's a PDF file
    if not fname.lower().endswith('.pdf'):
        print(json.dumps({}))
        return
    
    # Extract text from PDF
    text = extract_pdf_text(fpath)
    
    # Create tags from extracted text
    # For simplicity, we'll just add the text as a single tag
    # In a real implementation, you might want to process the text more
    tags = {}
    if text:
        # Limit text size to avoid excessive indexing
        max_text_length = 10000
        if len(text) > max_text_length:
            text = text[:max_text_length] + "..."
        
        tags["pdf_content"] = text
        
        # Extract title from first line
        lines = text.strip().split('\n')
        if lines:
            title = lines[0].strip()
            if title:
                tags["title"] = title
    
    # Return the tags
    print(json.dumps(tags))


if __name__ == "__main__":
    main()
