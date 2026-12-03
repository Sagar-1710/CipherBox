# CipherBox

A local, encrypted password manager for Windows with a modern PySide6
interface, a master password protected by Argon2id, and a second factor
(TOTP) required on every unlock.

No cloud. No telemetry. The vault is a single SQLite file on your PC, and every
entry is encrypted with AES-256-GCM.

![CipherBox logo](assets/logo/cipherbox-logo-preview.png)

## Features

- Create, unlock and lock a local vault
- Master password + 6-digit TOTP (authenticator app) on every unlock
- 10 one-time recovery codes, stored only as SHA-256 hashes
- Add, edit, delete, search and categorise entries; mark favourites
- One-click copy for username and password, with a 20-second clipboard clear
- Show/hide password, per-entry notes
- Password generator with length, character classes, ambiguous-character
  filter and a live strength meter
- Encrypted backup export/import (`.cbx`)
- Auto-lock after inactivity (5 minutes by default) and optional lock on
  minimize
- Increasing delay after 5 failed unlock attempts
- Dark and light themes, frameless custom title bar, collapsible sidebar,
  page fade and slide animations
- Custom SVG icon set and original CipherBox logo (no emojis anywhere)

## Security design

| Concern | Implementation |
| --- | --- |
| Key derivation | Argon2id (`argon2-cffi`), 64 MiB memory, 3 iterations, 4 lanes, random 16-byte salt |
| Encryption | AES-256-GCM (`cryptography`), fresh 12-byte nonce per encryption |
| Master password | Never stored; a key-verification token proves a derived key is correct |
| 2FA | TOTP secret stored encrypted inside the vault; recovery codes stored as hashes |
| Key lifetime | Only in a `bytearray` while unlocked; zeroed on lock |
| Storage | SQLite holds salt, KDF parameters, nonces, ciphertext and metadata only |
| Clipboard | Cleared after the configured delay, only if the content is still ours; kept out of Win+V history and cloud sync |
| Failures | Delay grows from 5 seconds after the 5th failure, capped at 5 minutes |

**Important:** CipherBox has not been independently audited. Do not rely on it
as the only copy of credentials you cannot afford to lose. Use the encrypted
backup feature and keep recovery codes offline.

## Tech stack

- Python 3.11+ (tested with 3.14)
- PySide6 6.12 with QSS
- `cryptography` 46.0.3 (AES-256-GCM)
- `argon2-cffi` (Argon2id)
- `pyotp`, `qrcode`, Pillow
- SQLite (standard library)
- PyInstaller and Inno Setup for packaging

## Project layout

```
cipherbox/
  main.py
  app/
    core/         crypto.py, kdf.py, totp.py, vault.py, generator.py
    db/           database.py, models.py
    ui/
      theme/      colors.py, styles.qss, stylesheet.py, fonts/
      components/ buttons, inputs, cards, title bar, dialogs, toast, entry row
      screens/    splash, create_vault, unlock, main, settings, dialogs
    services/     autolock.py, clipboard.py, backup.py
  assets/
    icons/        30 custom 24x24 outline SVGs
    logo/         full, icon, monochrome, PNG previews, multi-size .ico
  tests/          core, vault, backup, database tests
  scripts/        icon generator and brand renderer
  installer/      Inno Setup script
  build.spec
  requirements.txt
```

## Run guide

### Requirements

- Windows 10 or 11
- Python 3.11 or newer

### Setup

From the project folder (Git Bash syntax shown):

```bash
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
```

### Start CipherBox

```bash
.venv/Scripts/python.exe main.py
```

Use a separate vault file during development if you do not want to touch your
real vault:

```bash
.venv/Scripts/python.exe main.py --vault ./dev-vault.db
```

The default vault lives at `%APPDATA%\CipherBox\cipherbox.db`.

### First run

1. Choose a master password of at least 8 characters. The strength meter is
   guidance, not a guarantee.
2. Scan the QR code with an authenticator app and confirm a 6-digit code.
3. Save the 10 recovery codes offline, confirm you saved them, and enter the
   vault.

On later launches: master password, then the current TOTP code. If the
authenticator is lost, choose "Use a recovery code" after entering the master
password.

### Shortcuts

| Shortcut | Action |
| --- | --- |
| `Ctrl+N` | New entry |
| `Ctrl+F` | Focus search |
| `Ctrl+L` | Lock the vault |

### Run the tests

```bash
.venv/Scripts/python.exe -m pytest
```

The suite covers AES-GCM round-trips and tamper detection, Argon2id
determinism and salts, TOTP and recovery codes, the generator, vault CRUD,
wrong password/OTP, recovery consumption, re-keying, tampered ciphertext,
plaintext-at-rest checks, and backup checksums/import.

## Build guide

### 1. Build the executable

```bash
.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
.venv/Scripts/pyinstaller --clean --noconfirm build.spec
```

The one-folder build is written to `dist/CipherBox/` with
`dist/CipherBox/CipherBox.exe`. The spec bundles `assets/` and uses
`assets/logo/cipherbox.ico`. `console=False` hides the terminal window.

### 2. Build the installer

Install [Inno Setup 6](https://jrsoftware.org/isinfo.php), then:

```bash
iscc installer/CipherBox.iss
```

or open `installer/CipherBox.iss` in the Inno Setup Compiler and press Build.
The installer is written to `installer_output/CipherBox-Setup-1.0.0.exe`.
It installs to `Program Files`, creates Start Menu and optional desktop
shortcuts, and registers an uninstaller.

### 3. Regenerate brand assets (optional)

```bash
.venv/Scripts/python.exe scripts/generate_icons.py
QT_QPA_PLATFORM=windows .venv/Scripts/python.exe scripts/render_brand.py
```

`generate_icons.py` rewrites the 30 SVG icons and three logo variants.
`render_brand.py` renders `cipherbox.png`, the documentation preview PNG and
the multi-size `cipherbox.ico` (16, 32, 48, 256).

## Settings and data

- Auto-lock: 1, 5, 10, 15, 30, 60 minutes or never
- Clipboard clear: 10, 20, 30 or 60 seconds
- Lock on minimize
- Dark/light theme
- Change master password (re-encrypts every entry)
- Export/import encrypted backup
- Backups are also protected by the master password and 2FA; the import
  replaces the current vault and requires the backup's password.

## Not in this version

Breach checking (HIBP k-anonymity), browser extension, Windows Hello unlock and
a password health report are planned for a later release.

## User guide

See [docs/user-guide.md](docs/user-guide.md).
