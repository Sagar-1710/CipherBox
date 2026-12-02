# Fonts

CipherBox requests **Inter** first, then **Segoe UI Variable** (Windows 11),
then **Segoe UI**.

Inter is not bundled to keep the installer small and to avoid shipping a
font without the user choosing to. If you want a pixel-identical look on
Windows 10 or older systems, install Inter from https://rsms.me/inter/ before
launching the app. No code change is required: `app/ui/theme/__init__.py`
sets the family fallback list at startup, and the logo PNG preview is rendered
with the same fallback.
