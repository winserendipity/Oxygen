; Run build.bat first: it creates dist\Oxygen.
#define AppName "Oxygen"
#define AppVersion "0.2.0"

[Setup]
AppId={{7C3E9B14-52A8-4F6D-9E21-0B8D4A6C1F35}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Winserendipity
AppPublisherURL=https://github.com/winserendipity/Oxygen
; Installs for the current user, so no administrator prompt
PrivilegesRequired=lowest
DefaultDirName={autopf}\{#AppName}
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=installer
SetupIconFile=assets\oxygen.ico
OutputBaseFilename=Oxygen-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\oxygen.ico
CloseApplications=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "dist\Oxygen\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "assets\oxygen.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\Oxygen.exe"; IconFilename: "{app}\oxygen.ico"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\Oxygen.exe"; IconFilename: "{app}\oxygen.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\Oxygen.exe"; Description: "Start {#AppName}"; Flags: nowait postinstall skipifsilent

[Code]
function HasWebView2: Boolean;
var
  Key, Version: String;
begin
  Key := 'Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';
  Result := RegQueryStringValue(HKLM, 'SOFTWARE\WOW6432Node\' + Key, 'pv', Version)
    or RegQueryStringValue(HKCU, 'Software\' + Key, 'pv', Version);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if (CurStep = ssPostInstall) and not HasWebView2 then
    SuppressibleMsgBox('Oxygen needs the Microsoft Edge WebView2 Runtime. '
      + 'Please install it from Microsoft before starting Oxygen.', mbInformation, MB_OK, IDOK);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Data: String;
begin
  Data := ExpandConstant('{%USERPROFILE}') + '\ai_workspace';
  { The default answer is No, so chats survive a silent uninstall. }
  if (CurUninstallStep = usPostUninstall) and DirExists(Data) then
    if SuppressibleMsgBox('Also delete your Oxygen chats, attachments and settings?',
        mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES then
      DelTree(Data, True, True, True);
end;
