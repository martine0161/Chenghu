; One-file Windows installer for the game. Build the game first
; (scripts/build_windows.py), then compile this file with Inno Setup 6.

[Setup]
AppId={{8C1F6B52-3A7E-4F0B-9C55-2D4E7A1B9F63}
AppName=Chenghu
AppVersion=1.1.0
AppPublisher=Martin Centeno y Piero Castillo
; Installs for the current user only, so no administrator password is needed.
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\Chenghu
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist
OutputBaseFilename=Chenghu-Setup
UninstallDisplayIcon={app}\Chenghu.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"

[Files]
Source: "..\dist\Chenghu\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autodesktop}\Chenghu"; Filename: "{app}\Chenghu.exe"; WorkingDir: "{app}"
Name: "{autoprograms}\Chenghu"; Filename: "{app}\Chenghu.exe"; WorkingDir: "{app}"

[Run]
Filename: "{app}\Chenghu.exe"; WorkingDir: "{app}"; Description: "Jugar ahora"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\data"
