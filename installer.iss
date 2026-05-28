; Inno Setup script — HeatLens Windows installer
; Compile with: "C:\Users\rolandchien\AppData\Local\Programs\Inno Setup 6\ISCC.exe" installer.iss
; Output: installer-output/HeatLens-Setup-1.0.0.exe
;
; This is a CONNECTED installer: it bundles the PyInstaller dist (Python
; runtime + all pip deps + app code) but NOT the Playwright Chromium
; browser. Chromium is downloaded on first launch by FirstRunDialog.
; That keeps setup.exe ~1.6 GB instead of ~2.5 GB.

#define MyAppName "HeatLens"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Roland Chien"
#define MyAppExeName "HeatLens.exe"

[Setup]
AppId={{B5A1C4E2-7E9F-4C8E-9B6D-3F2A1B5C8D6E}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppMutex=HeatLens_Singleton_Mutex
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=installer-output
OutputBaseFilename={#MyAppName}-Setup-{#MyAppVersion}
SetupIconFile=assets\icon.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName} {#MyAppVersion}
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\HeatLens\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{commondesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent

; No [UninstallDelete] — user data (Chromium, output/, .env) lives in
; %LOCALAPPDATA%\HeatLens\ which the installer never writes to. Leave it
; on uninstall so reinstall keeps the user's API keys + saved outputs.
; If you want a clean wipe: manually delete %LOCALAPPDATA%\HeatLens\
