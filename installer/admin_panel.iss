#define AdminName "PNGТубер — админ-панель"
#define AdminVersion "1.0.0"
#define AdminExeName "pngtuber_admin.exe"

[Setup]
AppId=PNGtuberAdminPanel
AppName={#AdminName}
AppVersion={#AdminVersion}
AppPublisher=PNGТубер
DefaultDirName={localappdata}\Programs\PNGТубер Админ-панель
DefaultGroupName={#AdminName}
UninstallDisplayIcon={app}\{#AdminExeName}
SetupIconFile=..\assets\pngtuber_icon.ico
OutputDir=..\dist
OutputBaseFilename=pngtuber_admin_setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"

[Files]
Source: "..\dist\pngtuber_admin.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\PNGТубер — админ-панель"; Filename: "{app}\{#AdminExeName}"; WorkingDir: "{app}"
Name: "{autodesktop}\PNGТубер — админ-панель"; Filename: "{app}\{#AdminExeName}"; WorkingDir: "{app}"

[Run]
Filename: "{app}\{#AdminExeName}"; Description: "Запустить админ-панель"; Flags: postinstall nowait skipifsilent
