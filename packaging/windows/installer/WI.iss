# Per-user installer; WI data is outside the install directory and survives uninstall.
#define MyAppName "WI Mission Control"
#define MyAppVersion "0.1.0"
#define MyAppPublisher "Whetzy Intelligence"
#define MyAppExeName "WI.exe"

[Setup]
AppId={{4F3E2A10-9B5D-4C3A-90A0-7F138F6E2D41}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\WI
DefaultGroupName=WI Mission Control
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
OutputDir=..\..\..\dist
OutputBaseFilename=WI-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\{#MyAppExeName}
CloseApplications=yes
RestartApplications=no
Uninstallable=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "..\..\..\dist\WI\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\..\..\dist\WI-ImportSecrets\*"; DestDir: "{app}\WI-ImportSecrets"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{userprograms}\WI Mission Control"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\WI Mission Control"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch WI Mission Control"; Flags: postinstall nowait skipifsilent
