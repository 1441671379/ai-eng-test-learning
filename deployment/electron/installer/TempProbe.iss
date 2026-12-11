; Test-only native Inno engine: exits before any application is installed.
[Setup]
AppName=English Learning Installer Temp Probe
AppVersion=1.0
PrivilegesRequired=lowest
CreateAppDir=no
Uninstallable=no
OutputBaseFilename=temp-probe
DisableStartupPrompt=yes
Compression=lzma2/fast

[Code]
function InitializeSetup: Boolean;
var
  ReportPath: String;
begin
  ReportPath := ExpandConstant('{param:PROBEREPORT|}');
  if ReportPath <> '' then
    SaveStringToFile(ReportPath, UTF8Encode(GetTempDir + #13#10 + ExpandConstant('{tmp}')), False);
  Result := False;
end;
