"""Prints the text of a PDF file with one of three libraries: python3 read.py pypdf|pdfminer|pymupdf FILE"""
import sys


def with_pypdf(path):
    from pypdf import PdfReader
    return "\n".join(page.extract_text() for page in PdfReader(path).pages)


def with_pdfminer(path):
    from pdfminer.high_level import extract_text
    return extract_text(path)


def with_pymupdf(path):
    import pymupdf
    return "\n".join(page.get_text() for page in pymupdf.open(path))


print({"pypdf": with_pypdf, "pdfminer": with_pdfminer, "pymupdf": with_pymupdf}[sys.argv[1]](sys.argv[2]))
