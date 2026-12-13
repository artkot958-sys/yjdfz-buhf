#define AppName "PNGТубер"
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
#define AppExeName "pngtuber.exe"

[Setup]
AppId=PNGtuberGrayCat
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=PNGТубер
DefaultDirName={localappdata}\Programs\PNGТубер
DefaultGroupName={#AppName}
UninstallDisplayIcon={app}\{#AppExeName}
SetupIconFile=..\assets\pngtuber_icon.ico
OutputDir=..\dist
OutputBaseFilename=pngtuber_setup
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
Source: "..\dist\pngtuber.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\PNGТубер"; Filename: "{app}\{#AppExeName}"; WorkingDir: "{app}"
Name: "{autodesktop}\PNGТубер"; Filename: "{app}\{#AppExeName}"; WorkingDir: "{app}"

[Run]
Filename: "{app}\{#AppExeName}"; Description: "Запустить PNGТубер"; Flags: postinstall nowait skipifsilent
