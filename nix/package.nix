{
  lib,
  buildHomeAssistantComponent,
}:
let
  manifest = lib.importJSON ../custom_components/speedbox/manifest.json;
in
buildHomeAssistantComponent {
  owner = "pschmitt";
  domain = "speedbox";
  inherit (manifest) version;

  src = lib.fileset.toSource {
    root = ../.;
    fileset = ../custom_components;
  };

  meta = {
    description = "Home Assistant custom component: Speedbox";
    homepage = "https://github.com/pschmitt/homeassistant-speedbox";
    changelog = "https://github.com/pschmitt/homeassistant-speedbox/releases";
    license = lib.licenses.gpl3Only;
    platforms = lib.platforms.linux;
  };
}
