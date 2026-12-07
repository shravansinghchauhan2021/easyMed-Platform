"""
Durable file storage for uploaded patient files.

Why this exists: Render's free web service has an ephemeral disk, so everything
written to ./uploads disappears on every redeploy. This module keeps the local
folder as a fast cache and ALSO keeps a private copy in Cloudinary:

    save a file locally  ->  push() uploads a private copy
    serve a file         ->  ensure_local() restores it from Cloudinary if the disk was wiped
    delete a file        ->  remove() deletes both copies

Files are uploaded with type="authenticated" (private): nobody can open them
from Cloudinary directly. The only way to read one is through the Flask routes,
which check that the logged-in user belongs to the case first.

Turned on by one environment variable, CLOUDINARY_URL
(cloudinary://API_KEY:API_SECRET@CLOUD_NAME). Without it the app behaves exactly
as before (local disk only), which is what you want for local development.
"""
import os
import requests

_UPLOAD_DIR = None
_IMAGING_DIR = None
_ready = False

# Cloudinary free plan: a raw (non-image) file may be at most 10 MB.
MAX_FILE_BYTES = 10 * 1024 * 1024
_PREFIX = 'easymed'


def _clean_env():
    """Tolerate the usual copy/paste slips in the CLOUDINARY_URL value: surrounding spaces or line
    breaks, quotes, or the label 'CLOUDINARY_URL=' pasted in front. Returns the cleaned value."""
    v = os.getenv('CLOUDINARY_URL', '')
    c = v.strip().strip('"\'').strip()
    if c.upper().startswith('CLOUDINARY_URL='):
        c = c.split('=', 1)[1].strip().strip('"\'').strip()
    if c != v:
        os.environ['CLOUDINARY_URL'] = c
    return c


def _diagnose(raw):
    """Yes/no facts about the value, safe to log (never prints any part of it)."""
    return {
        'length': len(raw),
        'starts_with_cloudinary://': raw.strip().startswith('cloudinary://'),
        'has_label_prefix': raw.strip().upper().startswith('CLOUDINARY_URL='),
        'has_whitespace_inside': any(ch.isspace() for ch in raw.strip()),
        'has_angle_brackets': ('<' in raw or '>' in raw),
        'has_at_sign': '@' in raw,
        'has_colon_after_scheme': ':' in raw.replace('cloudinary://', '', 1),
    }


def enabled():
    return bool(os.getenv('CLOUDINARY_URL', '').strip())


def init(upload_dir, imaging_dir):
    """Remember the two local folders and configure the SDK. Safe to call once at start-up."""
    global _UPLOAD_DIR, _IMAGING_DIR, _ready
    _UPLOAD_DIR = os.path.abspath(upload_dir)
    _IMAGING_DIR = os.path.abspath(imaging_dir)
    if not enabled():
        print(">>> [STORAGE] CLOUDINARY_URL not set: files are kept on the local disk only "
              "(they are lost on redeploy).", flush=True)
        return False
    raw = os.getenv('CLOUDINARY_URL', '')
    _clean_env()
    try:
        import cloudinary
        cloudinary.config(secure=True)          # reads CLOUDINARY_URL from the environment
        cfg = cloudinary.config()
        if any(ch in os.environ.get('CLOUDINARY_URL', '') for ch in '<> '):
            raise ValueError("CLOUDINARY_URL still contains a placeholder (< >) or a space; paste the real values")
        if not (cfg.cloud_name and cfg.api_key and cfg.api_secret):
            raise ValueError("CLOUDINARY_URL is incomplete (needs cloud name, API key and secret)")
        _ready = True
        print(f">>> [STORAGE] Durable storage ON (Cloudinary cloud '{cfg.cloud_name}').", flush=True)
    except Exception as e:
        _ready = False
        print(f">>> [STORAGE] ERROR: could not configure Cloudinary: {e}", flush=True)
        print(f">>> [STORAGE] value check (no secrets shown): {_diagnose(raw)}", flush=True)
    return _ready


def _public_id(local_path):
    """Map a local file path to a stable Cloudinary id, e.g. easymed/imaging/2026_scan.dcm"""
    folder = os.path.abspath(os.path.dirname(local_path))
    tag = 'imaging' if folder == _IMAGING_DIR else 'files'
    return f"{_PREFIX}/{tag}/{os.path.basename(local_path)}"


def push(local_path):
    """Upload a freshly saved local file. Returns True on success.
    Never raises: a failure is logged loudly and the local copy keeps working until the next redeploy."""
    if not _ready:
        return False
    try:
        size = os.path.getsize(local_path)
        if size > MAX_FILE_BYTES:
            print(f">>> [STORAGE] ERROR: {os.path.basename(local_path)} is {size} bytes, over the "
                  f"{MAX_FILE_BYTES}-byte Cloudinary limit; NOT stored durably.", flush=True)
            return False
        import cloudinary.uploader
        cloudinary.uploader.upload(
            local_path,
            resource_type='raw',
            type='authenticated',
            public_id=_public_id(local_path),
            overwrite=True,
            invalidate=True,
        )
        return True
    except Exception as e:
        print(f">>> [STORAGE] ERROR: upload of {os.path.basename(local_path)} failed: {e}", flush=True)
        return False


def ensure_local(local_path):
    """Make sure local_path exists, restoring it from Cloudinary if the disk was wiped.
    Returns True if the file is now on disk."""
    if os.path.isfile(local_path):
        return True
    if not _ready:
        return False
    try:
        import cloudinary.utils
        pid = _public_id(local_path)
        url = cloudinary.utils.private_download_url(pid, '', resource_type='raw', type='authenticated')
        r = requests.get(url, timeout=20)
        if r.status_code != 200 or not r.content:
            print(f">>> [STORAGE] restore of {pid} failed: HTTP {r.status_code}", flush=True)
            return False
        os.makedirs(os.path.dirname(local_path), exist_ok=True)
        tmp = local_path + '.part'
        with open(tmp, 'wb') as fh:
            fh.write(r.content)
        os.replace(tmp, local_path)
        return True
    except Exception as e:
        print(f">>> [STORAGE] ERROR: restore of {os.path.basename(local_path)} failed: {e}", flush=True)
        return False


def remove(local_path):
    """Delete both the local copy and the Cloudinary copy (used when a patient deletes their account)."""
    if os.path.isfile(local_path):
        try:
            os.remove(local_path)
        except OSError:
            pass
    if not _ready:
        return
    try:
        import cloudinary.uploader
        cloudinary.uploader.destroy(_public_id(local_path), resource_type='raw', type='authenticated', invalidate=True)
    except Exception as e:
        print(f">>> [STORAGE] ERROR: delete of {os.path.basename(local_path)} failed: {e}", flush=True)
