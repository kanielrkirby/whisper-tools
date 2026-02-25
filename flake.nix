{
  description = "whisper-tools - Voice and text tools using OpenAI";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";
    whispaste.url = "path:./whispaste";
    whispeak.url = "path:./whispeak";
  };

  outputs = { self, nixpkgs, whispaste, whispeak }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" "x86_64-darwin" "aarch64-darwin" ];
      forAllSystems = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});
    in
    {
      packages = forAllSystems (pkgs: {
        whispaste = whispaste.packages.${pkgs.stdenv.hostPlatform.system}.default or whispaste.defaultPackage.${pkgs.stdenv.hostPlatform.system};
        whispeak = whispeak.packages.${pkgs.stdenv.hostPlatform.system}.default;
        default = pkgs.buildEnv {
          name = "whisper-tools";
          paths = [
            (whispaste.packages.${pkgs.stdenv.hostPlatform.system}.default or whispaste.defaultPackage.${pkgs.stdenv.hostPlatform.system})
            whispeak.packages.${pkgs.stdenv.hostPlatform.system}.default
          ];
        };
      });

      devShells = forAllSystems (pkgs: {
        default = pkgs.mkShell {
          buildInputs = with pkgs.python312Packages; [
            pkgs.python312
            openai
            python-dotenv
            sounddevice
            pyperclip
            pynput
            setuptools
            build
            twine
          ] ++ [
            pkgs.portaudio
            pkgs.libnotify
            pkgs.nfpm
          ] ++ pkgs.lib.optionals pkgs.stdenv.isLinux [
            pkgs.wl-clipboard
            pkgs.xclip
            pkgs.xdotool
            pkgs.ydotool
            pkgs.wtype
          ];
          shellHook = ''
            echo "whisper-tools development environment"
            echo "Available packages:"
            echo "  whispaste - Voice-to-paste tool"
            echo "  whispeak  - Text-to-speech from clipboard"
            echo ""
            echo "Build commands:"
            echo "  nix build .#whispaste"
            echo "  nix build .#whispeak"
            echo "  nix build .#default  # Both tools"
          '';
        };
      });
    };
}
