; WhoPass kurulum betiği (Inno Setup 6). build.ps1 tarafından derlenir.
#ifndef AppVersion
  #define AppVersion "1.3.0"
#endif

[Setup]
AppId={{6B0F2C54-3C5E-4E0E-9B8A-5C7A2E1D7A11}
AppName=WhoPass
AppVersion={#AppVersion}
AppPublisher=WhoPass
DefaultDirName={autopf}\WhoPass
DefaultGroupName=WhoPass
UninstallDisplayIcon={app}\WhoPass.exe
SetupIconFile=assets\whopass.ico
OutputDir=installer
OutputBaseFilename=WhoPass-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=lowest
ArchitecturesInstallIn64BitMode=x64compatible
ChangesEnvironment=yes
WizardStyle=modern

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "addtopath"; Description: "WhoPass'ı PATH'e ekle (terminalde 'WhoPass' yazarak çalıştır)"; GroupDescription: "Komut satırı:"

[Files]
Source: "dist\WhoPass\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
; Uygulama penceresi (web arayüzü ve komut satırı buradan açılır)
Name: "{group}\WhoPass"; Filename: "{app}\WhoPass.exe"; WorkingDir: "{userdocs}"
; Doğrudan komut satırı menüsü
Name: "{group}\WhoPass (Komut satırı)"; Filename: "{app}\WhoPass.exe"; Parameters: "cli-menu"; WorkingDir: "{userdocs}"
; Doğrudan web arayüzü
Name: "{group}\WhoPass (Web arayüzü)"; Filename: "{app}\WhoPass.exe"; Parameters: "web"; WorkingDir: "{userdocs}"
Name: "{autodesktop}\WhoPass"; Filename: "{app}\WhoPass.exe"; WorkingDir: "{userdocs}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Environment"; ValueType: expandsz; ValueName: "Path"; \
  ValueData: "{olddata};{app}"; Check: NeedsAddPath(ExpandConstant('{app}')); Tasks: addtopath

[Run]
Filename: "{app}\WhoPass.exe"; Description: "WhoPass'ı başlat"; Flags: postinstall nowait skipifsilent unchecked; WorkingDir: "{userdocs}"

[Code]
function NeedsAddPath(Param: string): Boolean;
var
  OrigPath: string;
begin
  if not RegQueryStringValue(HKEY_CURRENT_USER, 'Environment', 'Path', OrigPath) then
  begin
    Result := True;
    exit;
  end;
  Result := Pos(';' + Lowercase(Param) + ';', ';' + Lowercase(OrigPath) + ';') = 0;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Path, AppDir: string;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    if RegQueryStringValue(HKEY_CURRENT_USER, 'Environment', 'Path', Path) then
    begin
      AppDir := ExpandConstant('{app}');
      Path := ';' + Path + ';';
      StringChangeEx(Path, ';' + AppDir + ';', ';', True);
      if Copy(Path, 1, 1) = ';' then Delete(Path, 1, 1);
      if Copy(Path, Length(Path), 1) = ';' then Delete(Path, Length(Path), 1);
      RegWriteExpandStringValue(HKEY_CURRENT_USER, 'Environment', 'Path', Path);
    end;
  end;
end;
