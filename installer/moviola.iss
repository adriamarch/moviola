; Instal·lador de Moviola Pro per a Windows (Inno Setup 6.4 o posterior) — tot en català.
; Compilar:  ISCC.exe /DAppVersion=7.5 installer\moviola.iss     (cal haver executat abans: pyinstaller moviola.spec)

#ifndef AppVersion
  #define AppVersion "7.5"
#endif
#define AppName "Moviola Pro"
#define AppExe  "Moviola.exe"

[Setup]
AppId={{B7C1F5A2-4D3E-4F6A-9C1B-5E2A7D8F0A31}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=Moviola
VersionInfoVersion={#AppVersion}
DefaultDirName={autopf}\Moviola Pro
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\release
OutputBaseFilename=Moviola-Installador-Windows
SetupIconFile=assets\moviola.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
WizardStyle=modern
WizardDarkStyle=dark
WizardImageFile=assets\wizard_164x302.png,assets\wizard_246x453.png,assets\wizard_328x604.png
WizardSmallImageFile=assets\wizard_small_55.png,assets\wizard_small_83.png,assets\wizard_small_110.png
Compression=lzma2/ultra64
SolidCompression=yes
ShowLanguageDialog=no
ChangesAssociations=yes
CloseApplications=yes
RestartApplications=no
SetupLogging=yes

[Languages]
Name: "ca"; MessagesFile: "compiler:Languages\Catalan.isl"

[Messages]
WelcomeLabel1=Et donem la benvinguda a [name]
WelcomeLabel2=Aquest assistent instal·larà [name/ver] a l'ordinador.%n%nMoviola Pro és un editor de vídeo multipista amb retalls, efectes, textos i subtítols automàtics.%n%nEs recomana tancar les altres aplicacions abans de continuar.
FinishedHeadingLabel=Tot a punt!
FinishedLabel=Moviola Pro ja està instal·lat a l'ordinador. Només cal obrir-lo i començar a editar.
FinishedLabelNoIcons=Moviola Pro ja està instal·lat a l'ordinador.

[CustomMessages]
ca.TaskFileAssoc=Obre els projectes .moviola amb Moviola Pro (doble clic)
ca.TaskGroupFiles=Fitxers:
ca.RunApp=Obre Moviola Pro ara
ca.DeleteData=Vols esborrar també les dades de Moviola Pro?%n%nInclou el registre, les còpies de recuperació i els models de subtítols descarregats (poden ocupar centenars de MB).%n%nCarpeta: %1%n%nEls teus projectes .moviola no s'esborraran.
ca.ProjectType=Projecte Moviola

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "assoc"; Description: "{cm:TaskFileAssoc}"; GroupDescription: "{cm:TaskGroupFiles}"

[Files]
Source: "..\dist\Moviola\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Registry]
Root: HKA; Subkey: "Software\Classes\.moviola\OpenWithProgids"; ValueType: string; ValueName: "Moviola.Project"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\Moviola.Project"; ValueType: string; ValueData: "{cm:ProjectType}"; Flags: uninsdeletekey; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\Moviola.Project\DefaultIcon"; ValueType: string; ValueData: "{app}\{#AppExe},0"; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\Moviola.Project\shell\open\command"; ValueType: string; ValueData: """{app}\{#AppExe}"" ""%1"""; Tasks: assoc

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:RunApp}"; Flags: nowait postinstall skipifsilent

[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Dades: String;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    Dades := ExpandConstant('{%USERPROFILE}\.moviola');
    if DirExists(Dades) and (not UninstallSilent) then
      if MsgBox(FmtMessage(CustomMessage('DeleteData'), [Dades]), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
        DelTree(Dades, True, True, True);
  end;
end;
