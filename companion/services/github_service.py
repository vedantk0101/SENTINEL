"""Safe GitHub push helper. Uses the user's existing Git and GitHub CLI credentials."""
from __future__ import annotations
import os, re, shutil, subprocess
from pathlib import Path
from typing import Any

_SECRET_NAMES = {'.env', '.env.local', '.env.production', 'id_rsa', 'id_ed25519', 'credentials.json'}

def _run(args: list[str], cwd: Path, timeout: int = 90) -> str:
    p = subprocess.run(args, cwd=str(cwd), capture_output=True, text=True, timeout=timeout, shell=False)
    if p.returncode:
        msg = (p.stderr or p.stdout or 'Command failed').strip()
        raise RuntimeError(msg[-1600:])
    return (p.stdout or '').strip()

def push_folder(folder: str, visibility: str = 'private', commit_message: str = 'Update from SENTINEL') -> dict[str, Any]:
    raw = Path(os.path.expandvars(os.path.expanduser(folder))).resolve()
    if not raw.exists() or not raw.is_dir():
        raise ValueError('Choose an existing folder before pushing to GitHub.')
    if visibility not in {'private', 'public'}:
        raise ValueError('Repository visibility must be public or private.')
    git = shutil.which('git')
    gh = shutil.which('gh')
    if not git:
        raise RuntimeError('Git is not installed or not on PATH. Install Git for Windows first.')
    if not gh:
        raise RuntimeError('GitHub CLI (gh) is required. Install it and run `gh auth login` once.')
    auth = subprocess.run([gh, 'auth', 'status'], cwd=str(raw), capture_output=True, text=True, shell=False)
    if auth.returncode:
        raise RuntimeError('GitHub CLI is not authenticated. Run `gh auth login` in PowerShell, then retry.')

    _run([git, 'init'], raw)
    # Refuse to publish obvious local secrets even if a .gitignore is missing.
    suspicious = []
    for candidate in raw.rglob('*'):
        if not candidate.is_file() or '.git' in candidate.parts or any(x in {'node_modules','venv','.venv','__pycache__'} for x in candidate.parts):
            continue
        if candidate.name.lower() not in _SECRET_NAMES and candidate.suffix.lower() not in {'.pem', '.p12', '.pfx'}:
            continue
        relative = candidate.relative_to(raw).as_posix()
        # A secret file is safe to leave on disk when Git ignores it. However,
        # if it is already tracked, .gitignore cannot protect it from being pushed.
        tracked = subprocess.run([git, 'ls-files', '--error-unmatch', '--', relative], cwd=str(raw), capture_output=True, text=True, shell=False).returncode == 0
        ignored = subprocess.run([git, 'check-ignore', '-q', '--', relative], cwd=str(raw), capture_output=True, text=True, shell=False).returncode == 0
        if tracked or not ignored:
            suspicious.append(relative)
    if visibility == 'public' and suspicious:
        raise RuntimeError('Public push blocked: possible secret files found: ' + ', '.join(suspicious[:12]) + '. Remove them or add them to .gitignore, then retry.')
    _run([git, 'add', '-A'], raw)
    staged = _run([git, 'status', '--porcelain'], raw)
    if not staged:
        return {'success': True, 'message': 'No changes to commit; checking the GitHub remote.', 'folder': str(raw)}
    # Commit identity must already be configured; do not invent a name/email.
    try:
        _run([git, 'commit', '-m', commit_message[:120]], raw)
    except RuntimeError as exc:
        if 'nothing to commit' not in str(exc).lower():
            raise
    remotes = _run([git, 'remote'], raw).splitlines()
    if not remotes:
        name = re.sub(r'[^A-Za-z0-9_.-]+', '-', raw.name).strip('-') or 'sentinel-project'
        visibility_flag = '--public' if visibility == 'public' else '--private'
        _run([gh, 'repo', 'create', name, visibility_flag, '--source', str(raw), '--remote', 'origin', '--push'], raw, timeout=180)
        remote_url = _run([git, 'remote', 'get-url', 'origin'], raw)
        return {'success': True, 'message': f'Created {visibility} GitHub repository and pushed the folder.', 'folder': str(raw), 'remote': remote_url}
    _run([git, 'push', '-u', 'origin', 'HEAD'], raw, timeout=180)
    remote_url = _run([git, 'remote', 'get-url', 'origin'], raw)
    return {'success': True, 'message': 'Committed and pushed changes to the configured GitHub remote.', 'folder': str(raw), 'remote': remote_url}
