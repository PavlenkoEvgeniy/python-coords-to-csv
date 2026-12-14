; Inno Setup script for the Coordinates TXT to CSV Windows installer.
; Build with:
;   ISCC.exe /DMyAppVersion=1.0.0 /DRepoRoot=<repo> \
;       /DSourceExe=<repo>\dist\CoordsToCsv-windows.exe \
;       /DOutputDir=<repo>\dist\installers packaging\windows\coords-to-csv.iss

#define MyAppName "Coordinates TXT to CSV"
#define MyAppPublisher "Pavlenko Evgeniy"
#define MyAppURL "https://github.com/PavlenkoEvgeniy/python-coords-to-csv"

#ifndef MyAppVersion
  #define MyAppVersion "0.0.0"
#endif
#ifndef RepoRoot
  #define RepoRoot "."
#endif
#ifndef SourceExe
  #define SourceExe "dist\CoordsToCsv-windows.exe"
#endif
#ifndef OutputDir
  #define OutputDir "dist\installers"
#endif

[Setup]
AppId={{3F6C8B2E-7A1D-4E59-9C42-8B1F5A6D2E73}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/issues
AppUpdatesURL={#MyAppURL}/releases
DefaultDirName={autopf}\Coordinates TXT to CSV
DefaultGroupName=Coordinates TXT to CSV
DisableProgramGroupPage=yes
PrivilegesRequired=admin
OutputDir={#OutputDir}
OutputBaseFilename=CoordsToCsv-{#MyAppVersion}-windows-setup
SetupIconFile={#RepoRoot}\assets\icon.ico
UninstallDisplayIcon={app}\CoordsToCsv.exe
UninstallDisplayName={#MyAppName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
VersionInfoVersion={#MyAppVersion}.0

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#SourceExe}"; DestDir: "{app}"; DestName: "CoordsToCsv.exe"; Flags: ignoreversion
Source: "{#RepoRoot}\LICENSE.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#RepoRoot}\README.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\CoordsToCsv.exe"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\CoordsToCsv.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\CoordsToCsv.exe"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
