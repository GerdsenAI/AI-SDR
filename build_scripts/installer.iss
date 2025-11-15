; Inno Setup Script for AI-SDR Windows Installer
; Requires Inno Setup 6: https://jrsoftware.org/isdl.php

#define MyAppName "AI-SDR"
#define MyAppVersion "1.2.0"
#define MyAppPublisher "AI-SDR Project"
#define MyAppURL "https://github.com/GerdsenAI/AI-SDR"
#define MyAppExeName "AI-SDR.exe"

[Setup]
; App information
AppId={{8F9A1B2C-3D4E-5F6A-7B8C-9D0E1F2A3B4C}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
LicenseFile=..\LICENSE
InfoBeforeFile=..\README.md
OutputDir=..\dist
OutputBaseFilename=AI-SDR-{#MyAppVersion}-Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=lowest
UninstallDisplayIcon={app}\{#MyAppExeName}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist\AI-SDR\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\config"
Type: filesandordirs; Name: "{app}\logs"
Type: filesandordirs; Name: "{app}\database"

[Code]
function InitializeSetup(): Boolean;
begin
  Result := True;
  if not WizardSilent() then
  begin
    MsgBox('Welcome to AI-SDR Setup!'#13#10#13#10 +
           'This will install AI-SDR - Intelligent Software Defined Radio.'#13#10#13#10 +
           'Requirements:'#13#10 +
           '- Windows 10/11'#13#10 +
           '- 8 GB RAM (16 GB recommended)'#13#10 +
           '- RTL-SDR or compatible SDR hardware'#13#10 +
           '- Optional: Local LLM (Ollama, LM Studio)'#13#10#13#10 +
           'Click Next to continue.',
           mbInformation, MB_OK);
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    if not WizardSilent() then
    begin
      MsgBox('AI-SDR has been installed successfully!'#13#10#13#10 +
             'Next steps:'#13#10 +
             '1. Install RTL-SDR drivers (if not done)'#13#10 +
             '2. (Optional) Install Ollama for AI features'#13#10 +
             '3. Launch AI-SDR from the Start Menu'#13#10#13#10 +
             'See the README for detailed instructions.',
             mbInformation, MB_OK);
    end;
  end;
end;
