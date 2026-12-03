# CipherBox User Guide

## Install and first launch

1. Run `CipherBox-Setup-1.0.0.exe` and follow the installer.
2. Launch CipherBox from the Start Menu or the desktop shortcut.
3. The splash screen fades into the setup flow on first use.

The vault is created at `%APPDATA%\CipherBox\cipherbox.db`. Nothing leaves
your computer.

## Create your vault

- Enter a master password. At least 8 characters are required; a long
  passphrase of several words is recommended.
- Repeat it and press **Create vault**.
- Your master password is never stored. If you forget it, the data cannot be
  recovered, even by the developer.

## Set up two-factor authentication

1. Install an authenticator app (Microsoft Authenticator, Google
   Authenticator, 1Password, Bitwarden Authenticator, etc.).
2. Scan the QR code, or type the setup key shown next to it.
3. Enter the 6-digit code and choose **Verify and continue**.
4. Save the ten recovery codes. Use **Copy all** or **Save to file**.
5. Tick **I have saved my recovery codes**, then **Enter vault**.

Each recovery code works once. Store them offline.

## Unlock and lock

- Enter your master password, then the current 6-digit code.
- If you lose your authenticator, enter the master password, choose
  **Use a recovery code** and enter one saved code. The code is consumed.
- **Lock vault** clears the encryption key from memory and the clipboard.
- CipherBox also locks after 5 minutes of inactivity by default and,
  optionally, whenever the window is minimized.

## Entries

- **New** or `Ctrl+N`: site, username, password, notes, category, favourite.
- **Generate** inside the form opens the password generator.
- Click a row to see its details. Use the copy icons for username and
  password.
- The eye icon reveals the password.
- The star marks a favourite; favourites sort to the top.
- The pencil edits, the trash icon deletes after confirmation.
- Search with `Ctrl+F`. Use the sidebar for All items, Favorites, or a
  category.

Search runs only in memory while unlocked; the database never sees plaintext.

## Clipboard

Copied usernames and passwords are removed from the clipboard after 20 seconds
by default (configurable). CipherBox only clears the clipboard if it still
contains the value it copied, so your other clipboard content is not touched.

Copies are also marked as private for Windows, so they are not added to the
Win+V clipboard history or synced to your other devices. Items copied before
this protection existed can still be listed in Win+V: open Win+V and choose
**Clear all** to remove them.

## Password generator

- Drag the length slider (8 to 64).
- Choose uppercase, lowercase, numbers and symbols.
- Enable **Avoid look-alike characters** to skip `I l 1 O 0 o`.
- The meter shows estimated entropy. Copy the password or choose
  **Use password** to fill the entry form.

## Settings

Open **Settings** at the bottom of the sidebar while the vault is unlocked:

- **Auto-lock after inactivity**: 1 to 60 minutes, or Never.
- **Clear clipboard**: 10 to 60 seconds.
- **Lock when minimized**: on or off.
- **Master password**: change it. Every entry is re-encrypted; 2FA and
  recovery codes stay the same.
- **Theme**: dark or light.
- **Backup**: export or import.

### Encrypted backup

**Export encrypted backup** writes a `.cbx` file. It contains the same
ciphertext as the database and is useless without the master password and
2FA. Keep it on an external drive or another safe location.

**Import backup** replaces the entire current vault. CipherBox asks for
confirmation, then locks and asks you to unlock with the backup's master
password. Import the right file: existing entries are replaced.

## Troubleshooting

**The 6-digit code is rejected.** Codes change every 30 seconds. Make sure the
computer clock is correct, then try the next code. If the clock is wrong, TOTP
verification will fail.

**I forgot the master password.** There is no recovery. Restore an encrypted
backup if you have one, using the password that was current when it was made.

**I lost my authenticator.** Unlock with the master password and a saved
recovery code. Plan to recreate the vault or re-enable 2FA afterwards; each
code is single-use.

**The window seems frozen after Continue.** Unlocking runs Argon2id
deliberately; it takes a moment and the pointer shows a busy state.

**Smart App Control blocks the executable.** Windows may block unsigned
applications. Build and sign the executable yourself, or allow it in Windows
Security. The Python source is not affected by this check.
