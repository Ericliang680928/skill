; iPhone 簡報鏡像 安裝程式（Inno Setup 6）
; 由 GitHub Actions 建置：ISCC /DAppVersion=x.y.z installer\PresentMirror.iss

#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
#define AppName "iPhone 簡報鏡像"
#define AppExe "PresentMirror.exe"
; uxplay-windows（GPL-3.0，github.com/leapbtw/uxplay-windows）：安裝時下載並核對 SHA-256
#define UxVersion "2.0.0.1736"
#define UxUrl "https://github.com/leapbtw/uxplay-windows/releases/download/2.0.0.1736/uxplaywindows-installer.msi"
#define UxSha "d499873a18403e7594ca5e780cc0833cfa58d6e3a794fa1d360f41be3eb78077"

[Setup]
AppId={{8C1F6C2A-4B7E-4F2B-9C1E-5A7D3E9B2F10}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
DefaultDirName={autopf}\PresentMirror
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
OutputDir=Output
OutputBaseFilename=PresentMirror-Setup-{#AppVersion}
SetupIconFile=..\app.ico
UninstallDisplayIcon={app}\{#AppExe}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes

[Languages]
#if FileExists(AddBackslash(CompilerPath) + "Languages\ChineseTraditional.isl")
Name: "zh"; MessagesFile: "compiler:Languages\ChineseTraditional.isl"
#elif FileExists(AddBackslash(SourcePath) + "ChineseTraditional.isl")
Name: "zh"; MessagesFile: "ChineseTraditional.isl"
#else
Name: "en"; MessagesFile: "compiler:Default.isl"
#endif

[Tasks]
Name: "uxplay"; Description: "下載並安裝 uxplay-windows {#UxVersion}（iPhone 鏡像接收器，約 92 MB；已安裝過可取消）"
Name: "rename"; Description: "iPhone 上顯示的名稱設為「PresentMirror」"
Name: "desktopicon"; Description: "建立桌面捷徑"
Name: "startup"; Description: "開機時自動啟動"; Flags: unchecked

[Files]
Source: "..\dist\PresentMirror\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{group}\環境檢查（上台前）"; Filename: "{app}\{#AppExe}"; Parameters: "--check"
Name: "{group}\編輯設定檔"; Filename: "{app}\{#AppExe}"; Parameters: "--edit-config"
Name: "{group}\使用說明"; Filename: "{win}\notepad.exe"; Parameters: """{app}\README.md"""
Name: "{group}\解除安裝 {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon
Name: "{userstartup}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: startup

[Run]
Filename: "msiexec.exe"; Parameters: "/i ""{tmp}\uxplaywindows-installer.msi"" /passive /norestart"; StatusMsg: "正在安裝 uxplay-windows…"; Tasks: uxplay; Flags: waituntilterminated
Filename: "{app}\{#AppExe}"; Description: "立即啟動 {#AppName}"; Flags: nowait postinstall skipifsilent

[Code]
var
  DownloadPage: TDownloadWizardPage;

procedure InitializeWizard;
begin
  DownloadPage := CreateDownloadPage('正在下載 uxplay-windows', '下載完成後會核對檔案是否完整。', nil);
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if (CurPageID = wpReady) and WizardIsTaskSelected('uxplay') then
  begin
    DownloadPage.Clear;
    DownloadPage.Add('{#UxUrl}', 'uxplaywindows-installer.msi', '{#UxSha}');
    DownloadPage.Show;
    try
      try
        DownloadPage.Download;
      except
        if not DownloadPage.AbortedByUser then
          SuppressibleMsgBox('uxplay-windows 下載失敗：' + #13#10 + GetExceptionMessage + #13#10#13#10 +
            '請確認網路後再試一次，或取消勾選「下載並安裝 uxplay-windows」，之後自行到 github.com/leapbtw/uxplay-windows 下載。',
            mbCriticalError, MB_OK, IDOK);
        Result := False;
      end;
    finally
      DownloadPage.Hide;
    end;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Dir: String;
begin
  if (CurStep = ssPostInstall) and WizardIsTaskSelected('rename') then
  begin
    { uxplay-windows 會讀取這個檔案當作 UxPlay 的參數 }
    Dir := ExpandConstant('{commonappdata}\uxplay-windows');
    ForceDirectories(Dir);
    SaveStringToFile(Dir + '\arguments.txt', '-n PresentMirror -nh', False);
  end;
end;
