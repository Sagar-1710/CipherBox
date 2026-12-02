; CipherBox installer script for Inno Setup 6.
;
; Build order:
;   1. .venv/Scripts/pyinstaller --clean --noconfirm build.spec
;   2. Open this file in Inno Setup Compiler and press Build, or run:
;        iscc installer\CipherBox.iss
;   3. The installer appears in installer_output\.

#define MyAppName "CipherBox"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "CipherBox"
#define MyAppExeName "CipherBox.exe"

[Setup]
AppId={{8E2E3D64-6C3F-4A0B-9A55-7C1D5F2A9B41}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=..\installer_output
OutputBaseFilename=CipherBox-Setup-{#MyAppVersion}
SetupIconFile=..\assets\logo\cipherbox.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=admin

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"; Flags: unchecked

[Files]
Source: "..\dist\CipherBox\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent
