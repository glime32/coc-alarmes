{ lib, stdenvNoCC, fetchurl, python3, makeWrapper, qt6, android-tools, scrcpy }:

let
  python = python3.withPackages (ps: with ps; [
    pyqt6 pillow numpy zstandard av rapidocr-onnxruntime
    google-api-python-client google-auth-oauthlib
  ]);
in
stdenvNoCC.mkDerivation (finalAttrs: {
  pname = "coc-alarmes";
  version = "1.1.0";

  src = fetchurl {
    url = "https://github.com/glime32/coc-alarmes/releases/download/v${finalAttrs.version}/coc-alarmes-${finalAttrs.version}-src.tar.gz";
    sha256 = "SHA256";
  };

  nativeBuildInputs = [ makeWrapper qt6.wrapQtAppsHook ];
  buildInputs = [ qt6.qtbase qt6.qtsvg qt6.qtwayland ];
  dontWrapQtApps = true;

  installPhase = ''
    PREFIX=$out PYTHON=${python.interpreter} sh packaging/common/install.sh
  '';

  postFixup = ''
    wrapProgram $out/bin/coc-alarmes "''${qtWrapperArgs[@]}" \
      --prefix PATH : ${lib.makeBinPath [ android-tools scrcpy ]}
  '';

  meta = {
    description = "Unofficial Clash of Clans fan tool: upgrade end times to Android phone alarms";
    homepage = "https://github.com/glime32/coc-alarmes";
    license = lib.licenses.mit;
    mainProgram = "coc-alarmes";
    platforms = lib.platforms.linux;
  };
})
