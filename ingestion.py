
"""
ingestion.py
Civic-Watchdog - Module 1

Responsibilities:
1. Read local and online tender PDFs.
2. Extract text page by page.
3. Redact detected personal information.
4. Discover PDF links on public notice websites.
5. Store original PDFs in AWS S3 or locally.
"""

import os
import re
from io import BytesIO
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse, unquote

import requests
import boto3

from bs4 import BeautifulSoup
from dotenv import load_dotenv
from pypdf import PdfReader


# --------------------------------------------------
# 1. PROJECT CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
SAMPLE_DIR = BASE_DIR / "sample_tenders"

SAMPLE_DIR.mkdir(exist_ok=True)

# Load AWS settings from .env
load_dotenv(BASE_DIR / ".env")

AWS_BUCKET = os.getenv("AWS_S3_BUCKET")
AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")


# --------------------------------------------------
# 2. PRIVACY REDACTION FUNCTION
# --------------------------------------------------

def redact_pii(text: str) -> str:
    """
    Removes common patterns of personal information
    from extracted tender text.

    This is pattern-based redaction, not guaranteed
    detection of every sensitive detail.
    """

    # Indian mobile phone numbers
    text = re.sub(
        r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)",
        "[REDACTED_PHONE]",
        text
    )

    # Aadhaar-like 12 digit numbers
    text = re.sub(
        r"(?<!\d)\d{4}[\s-]?\d{4}[\s-]?\d{4}(?!\d)",
        "[REDACTED_ID]",
        text
    )

    # PAN-like numbers
    text = re.sub(
        r"\b[A-Z]{5}\d{4}[A-Z]\b",
        "[REDACTED_PAN]",
        text,
        flags=re.IGNORECASE
    )

    # Bank account numbers near account labels
    text = re.sub(
        r"(?i)\b(?:bank\s+)?(?:account|a/c)"
        r"(?:\s*(?:number|no\.?))?\s*[:#-]?\s*\d{9,18}\b",
        "[REDACTED_BANK_ACCOUNT]",
        text
    )

    return text


# --------------------------------------------------
# 3. LOCAL STORAGE FUNCTION
# --------------------------------------------------

def save_pdf_locally(pdf_bytes: bytes, filename: str) -> str:
    """
    Saves the original PDF inside sample_tenders/.
    Returns its local file path.
    """

    safe_filename = Path(filename).name or "tender.pdf"
    file_path = SAMPLE_DIR / safe_filename

    file_path.write_bytes(pdf_bytes)

    print(f"[Storage] PDF saved locally: {file_path}")

    return str(file_path)


# --------------------------------------------------
# 4. AWS S3 STORAGE FUNCTION
# --------------------------------------------------

def upload_to_s3(pdf_bytes: bytes, filename: str):
    """
    Uploads the original PDF to AWS S3.

    If AWS bucket configuration or upload fails,
    saves the PDF locally instead.
    """

    if not AWS_BUCKET:
        print("[Storage] AWS bucket not configured.")
        return save_pdf_locally(pdf_bytes, filename)

    try:
        s3 = boto3.client(
            "s3",
            region_name=AWS_REGION
        )

        safe_filename = Path(filename).name or "tender.pdf"
        s3_key = f"tenders/{safe_filename}"

        s3.upload_fileobj(
            BytesIO(pdf_bytes),
            AWS_BUCKET,
            s3_key,
            ExtraArgs={"ContentType": "application/pdf"}
        )

        location = f"s3://{AWS_BUCKET}/{s3_key}"

        print(f"[Storage] Uploaded to AWS S3: {location}")

        return location

    except Exception as error:
        print(f"[Storage] S3 upload failed: {error}")
        print("[Storage] Switching to local storage.")

        return save_pdf_locally(pdf_bytes, filename)


# --------------------------------------------------
# 5. PDF DOWNLOADER / LOCAL FILE READER
# --------------------------------------------------

def get_pdf_bytes(pdf_path_or_url=None):
    """
    Gets PDF bytes from a URL or local file.

    If no input is provided, searches the local
    sample_tenders folder for a sample PDF.
    """

    if not pdf_path_or_url:

        sample_file = SAMPLE_DIR / "Tender_Chikhloli.pdf"

        if not sample_file.exists():
            available = sorted(SAMPLE_DIR.glob("*.pdf"))

            if not available:
                raise FileNotFoundError(
                    "No sample PDF found. Add a PDF to sample_tenders/."
                )

            sample_file = available[0]

        print("[Ingestion] Loading local sample PDF.")

        return (
            sample_file.read_bytes(),
            sample_file.name,
            None
        )

    # Online PDF URL
    if pdf_path_or_url.lower().startswith(("http://", "https://")):

        print("[Ingestion] Downloading PDF from URL...")

        response = requests.get(
            pdf_path_or_url,
            timeout=30,
            headers={"User-Agent": "Civic-Watchdog/1.0"}
        )

        response.raise_for_status()

        pdf_bytes = response.content

        filename = unquote(
            Path(urlparse(pdf_path_or_url).path).name
        ) or "downloaded_tender.pdf"

        return pdf_bytes, filename, pdf_path_or_url

    # Local PDF path
    local_path = Path(pdf_path_or_url)

    if not local_path.is_absolute():
        local_path = BASE_DIR / local_path

    if not local_path.is_file():
        raise FileNotFoundError(
            f"PDF file not found: {local_path}"
        )

    print("[Ingestion] Opening local PDF...")

    return (
        local_path.read_bytes(),
        local_path.name,
        None
    )


# --------------------------------------------------
# 6. MAIN PDF INGESTION FUNCTION
# --------------------------------------------------

def fetch_tender_pdf(pdf_path_or_url=None, source_page_url=None):
    """
    Reads a local PDF or downloads an online PDF.

    Extracts text page by page, redacts detected PII,
    and stores the original PDF in S3 or locally.

    Returns structured tender information.
    """

    retrieved_at = datetime.now(timezone.utc).isoformat()

    # Get the original PDF
    pdf_bytes, filename, pdf_url = get_pdf_bytes(
        pdf_path_or_url
    )

    # Store original PDF before text processing
    storage_location = upload_to_s3(
        pdf_bytes,
        filename
    )

    # Read the PDF from memory
    reader = PdfReader(BytesIO(pdf_bytes))

    pages_text = []
    page_references = []

    # Extract every page separately
    for index, page in enumerate(reader.pages):

        raw_text = page.extract_text() or ""

        clean_text = redact_pii(raw_text)

        page_number = index + 1

        pages_text.append({
            "page_number": page_number,
            "text": clean_text.strip()
        })

        page_references.append({
            "page_number": page_number,
            "reference": f"{filename} - Page {page_number}"
        })

    result = {
        "document_name": filename,
        "pdf_url": pdf_url,
        "page_references": page_references,
        "retrieved_at": retrieved_at,
        "total_pages": len(reader.pages),
        "pages_text": pages_text
    }

    print("[Ingestion] PDF successfully processed!")
    print(f"[Storage] Original document: {storage_location}")

    return result


# --------------------------------------------------
# 7. AUTOMATED MUNICIPAL NOTICE SCRAPER
# --------------------------------------------------

def sync_latest_notices(portal_url):
    """
    Visits a public municipal notice webpage,
    discovers links to PDF files, downloads them,
    and stores the extracted document metadata.

    This scans PDF links on the supplied webpage.
    It does not crawl the entire website.
    """

    print(f"[Scraper] Visiting: {portal_url}")

    response = requests.get(
        portal_url,
        timeout=30,
        headers={"User-Agent": "Civic-Watchdog/1.0"}
    )

    response.raise_for_status()

    soup = BeautifulSoup(
        response.text,
        "html.parser"
    )

    pdf_links = set()

    # Find all links on the webpage
    for link in soup.find_all("a", href=True):

        href = link["href"].strip()

        full_url = urljoin(portal_url, href)

        # Check whether the link points to a PDF
        if urlparse(full_url).path.lower().endswith(".pdf"):
            pdf_links.add(full_url)

    print(f"[Scraper] Found {len(pdf_links)} PDF links.")

    downloaded_notices = []

    # Download and process each PDF
    for pdf_url in sorted(pdf_links):

        try:
            print(f"[Scraper] Processing: {pdf_url}")

            data = fetch_tender_pdf(
                pdf_url,
                source_page_url=portal_url
            )

            # Save metadata for this notice
            metadata = {
                "document_name": data["document_name"],
                "pdf_url": data["pdf_url"],
                "retrieved_at": data["retrieved_at"],
                "total_pages": data["total_pages"],
                "page_references": data["page_references"]
            }

            downloaded_notices.append(metadata)

        except Exception as error:
            print(
                f"[Scraper] Failed to process {pdf_url}: {error}"
            )

    print(
        f"[Scraper] Successfully processed "
        f"{len(downloaded_notices)} notices."
    )

    return downloaded_notices


# --------------------------------------------------
# 8. SELF TEST
# --------------------------------------------------

if __name__ == "__main__":

    print("\n===== CIVIC-WATCHDOG INGESTION TEST =====\n")

    try:

        # Test local sample PDF
        data = fetch_tender_pdf(None)

        print("\nDocument Name:", data["document_name"])
        print("Total Pages:", data["total_pages"])

        print("\nPage References:")

        for reference in data["page_references"]:
            print(reference)

        print("\nFirst Page Text:")

        if data["pages_text"]:
            print(data["pages_text"][0]["text"][:300])

        print("\nINGESTION TEST PASSED!")

    except Exception as error:

        print("\nINGESTION TEST FAILED!")
        print("Reason:", error)
