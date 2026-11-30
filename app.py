
from flask import Flask, request, render_template_string
import hashlib
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from werkzeug.utils import secure_filename

# Import blockchain functions
from blockchain import register_on_chain, verify_on_chain

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

DATABASE = Path(__file__).with_name("certificates.db")


# ---------------- DATABASE ----------------

def connect_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_db():
    with connect_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS certificates (
                certificate_id TEXT PRIMARY KEY,
                recipient TEXT NOT NULL,
                filename TEXT NOT NULL,
                file_hash TEXT NOT NULL,
                issued_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'VALID'
            )
        """)


# ---------------- PDF HASHING ----------------

def get_pdf_hash(file):
    if not file or not file.filename:
        return None, None, "Please select a PDF file."

    filename = secure_filename(file.filename)

    if not filename or not filename.lower().endswith(".pdf"):
        return None, None, "Only PDF files are allowed."

    data = file.read()

    if not data:
        return None, None, "The selected file is empty."

    if not data.startswith(b"%PDF-"):
        return None, None, "The file does not appear to be a PDF."

    return filename, hashlib.sha256(data).hexdigest(), None


# ---------------- HTML PAGE ----------------

PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Blockchain Certificate Verification</title>

<style>
body {
    font-family: Arial, sans-serif;
    background: #f1f5f9;
    margin: 0;
    padding: 25px 15px;
    color: #243447;
}
.container {
    max-width: 760px;
    margin: auto;
}
.card {
    background: white;
    padding: 24px;
    margin-bottom: 20px;
    border-radius: 12px;
    box-shadow: 0 3px 12px #dbe1e8;
}
h1, h2 { color: #1e3a5f; }
h1 { text-align: center; }
label { display: block; margin-top: 14px; }
input {
    box-sizing: border-box;
    width: 100%;
    padding: 10px;
    margin-top: 6px;
}
button {
    margin-top: 18px;
    padding: 12px 18px;
    background: #1e3a5f;
    color: white;
    border: none;
    border-radius: 6px;
    cursor: pointer;
}
.result {
    padding: 14px;
    margin-top: 15px;
    border-radius: 8px;
    background: #eff6ff;
    overflow-wrap: anywhere;
}
.success { background: #dcfce7; }
.error { background: #fee2e2; }
.hash { font-family: monospace; }
small { color: #52606d; }
</style>
</head>

<body>
<div class="container">

<h1>Blockchain Certificate Verification System</h1>

<p style="text-align:center">
Register certificates and verify their authenticity using
SHA-256 hashing and the Ethereum Sepolia blockchain.
</p>

<div class="card">
<h2>1. Register a Certificate</h2>

<form action="/register" method="POST"
enctype="multipart/form-data">

<label>Recipient name</label>
<input name="recipient" maxlength="100" required>

<label>Certificate PDF</label>
<input type="file" name="certificate"
accept=".pdf,application/pdf" required>

<button type="submit">Register Certificate</button>
</form>
</div>

{% if registration %}
<div class="card result success">
<h2>Certificate Registered Successfully!</h2>

<p><strong>Certificate ID:</strong>
{{ registration.certificate_id }}</p>

<p><strong>Recipient:</strong>
{{ registration.recipient }}</p>

<p><strong>SHA-256:</strong></p>
<p class="hash">{{ registration.file_hash }}</p>

<p><strong>Blockchain transaction:</strong></p>
<p class="hash">{{ registration.tx_hash }}</p>

<p><strong>Network:</strong> Ethereum Sepolia Testnet</p>

<p>Save your certificate ID for future verification.</p>
</div>
{% endif %}

<div class="card">
<h2>2. Verify a Certificate</h2>

<form action="/verify" method="POST"
enctype="multipart/form-data">

<label>Certificate ID</label>
<input name="certificate_id"
placeholder="Example: CERT-ABC123" required>

<label>Certificate PDF</label>
<input type="file" name="certificate"
accept=".pdf,application/pdf" required>

<button type="submit">Verify Certificate</button>
</form>
</div>

{% if verification %}
<div class="card result {{ 'success' if verification.ok else 'error' }}">

<h2>{{ verification.heading }}</h2>
<p>{{ verification.message }}</p>

{% if verification.certificate_id %}
<p><strong>Certificate ID:</strong>
{{ verification.certificate_id }}</p>
{% endif %}

{% if verification.file_hash %}
<p><strong>Uploaded file SHA-256:</strong></p>
<p class="hash">{{ verification.file_hash }}</p>
{% endif %}

{% if verification.issuer %}
<p><strong>Blockchain issuer:</strong>
{{ verification.issuer }}</p>
{% endif %}

{% if verification.issued_at %}
<p><strong>Blockchain issue time (UTC):</strong>
{{ verification.issued_at }}</p>
{% endif %}

</div>
{% endif %}

{% if error %}
<div class="card result error">{{ error }}</div>
{% endif %}

<p><small>
Blockchain: Ethereum Sepolia Testnet |
Local database: SQLite |
Hash algorithm: SHA-256
</small></p>

</div>
</body>
</html>
"""


# ---------------- HOME ----------------

@app.route("/")
def home():
    return render_template_string(PAGE)


# ---------------- REGISTER ----------------

@app.route("/register", methods=["POST"])
def register():

    recipient = request.form.get("recipient", "").strip()

    if not recipient:
        return render_template_string(
            PAGE, error="Please enter the recipient's name."
        )

    filename, file_hash, error = get_pdf_hash(
        request.files.get("certificate")
    )

    if error:
        return render_template_string(PAGE, error=error)

    certificate_id = "CERT-" + uuid.uuid4().hex[:12].upper()
    issued_at = datetime.now(timezone.utc).isoformat()

    try:
        # First register the certificate on blockchain
        tx_hash = register_on_chain(certificate_id, file_hash)

        # Save local details only after successful blockchain transaction
        with connect_db() as db:
            db.execute("""
                INSERT INTO certificates
                (certificate_id, recipient, filename,
                 file_hash, issued_at, status)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                certificate_id,
                recipient,
                filename,
                file_hash,
                issued_at,
                "VALID"
            ))

    except Exception as e:
        app.logger.exception("Certificate registration failed")

        return render_template_string(
            PAGE,
            error="Registration failed: " + str(e)
        )

    registration = {
        "certificate_id": certificate_id,
        "recipient": recipient,
        "file_hash": file_hash,
        "tx_hash": tx_hash
    }

    return render_template_string(
        PAGE,
        registration=registration
    )


# ---------------- VERIFY ----------------

@app.route("/verify", methods=["POST"])
def verify():

    certificate_id = request.form.get(
        "certificate_id", ""
    ).strip().upper()

    filename, file_hash, error = get_pdf_hash(
        request.files.get("certificate")
    )

    if error:
        return render_template_string(PAGE, error=error)

    try:
        # Verify directly using the smart contract
        exists, hash_matches, revoked, issuer, issued_at = (
            verify_on_chain(certificate_id, file_hash)
        )

        if not exists:
            result = {
                "ok": False,
                "heading": "Certificate Not Found",
                "message": "This certificate ID is not registered on the blockchain."
            }

        elif revoked:
            result = {
                "ok": False,
                "heading": "Certificate Revoked",
                "message": "This certificate has been revoked by the issuer."
            }

        elif hash_matches:
            issue_time = datetime.fromtimestamp(
                int(issued_at), timezone.utc
            ).strftime("%Y-%m-%d %H:%M:%S")

            result = {
                "ok": True,
                "heading": "Certificate Verified Successfully!",
                "message": (
                    "The certificate exists on the Sepolia blockchain "
                    "and the uploaded PDF hash matches the registered hash."
                ),
                "issuer": issuer,
                "issued_at": issue_time
            }

        else:
            result = {
                "ok": False,
                "heading": "Hash Mismatch",
                "message": (
                    "The certificate ID exists, but the uploaded PDF "
                    "does not match the original registered file."
                ),
                "issuer": issuer
            }

    except Exception as e:
        app.logger.exception("Blockchain verification failed")

        return render_template_string(
            PAGE,
            error="Blockchain verification failed: " + str(e)
        )

    result["certificate_id"] = certificate_id
    result["file_hash"] = file_hash

    return render_template_string(
        PAGE,
        verification=result
    )


# ---------------- FILE SIZE ERROR ----------------

@app.errorhandler(413)
def too_large(error):
    return render_template_string(
        PAGE,
        error="File too large. Maximum upload size is 10 MB."
    ), 413


# ---------------- START APPLICATION ----------------

initialize_db()

if __name__ == "__main__":
    app.run(debug=True)
