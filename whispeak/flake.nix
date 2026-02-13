{
  description = "whispeak - Simple text-to-speech from clipboard";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";
  };

  outputs = { self, nixpkgs }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" "x86_64-darwin" "aarch64-darwin" ];
      forAllSystems = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});
    in
    {
      packages = forAllSystems (pkgs: {
        default = pkgs.python312Packages.buildPythonApplication {
          pname = "whispeak";
          version = "0.1.0";
          pyproject = true;
          src = ./.;
          propagatedBuildInputs = with pkgs.python312Packages; [
            openai
            python-dotenv
            sounddevice
            cffi
            numpy
            pyperclip
            pynput
          ];
          nativeBuildInputs = [ pkgs.python312Packages.setuptools ];
          buildInputs = [
            pkgs.portaudio
            pkgs.libnotify
          ] ++ pkgs.lib.optionals pkgs.stdenv.isLinux [
            pkgs.wl-clipboard
            pkgs.xclip
          ];
          meta = {
            description = "Simple text-to-speech from clipboard";
            license = pkgs.lib.licenses.mit;
          };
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
          ];
          shellHook = ''
            if [ -f .env ]; then
              set -a
              source .env
              set +a
            fi
            echo "whispeak development environment"
            echo "  nix build              # Build Nix package"
            echo "  python -m build        # Build PyPI wheel/sdist"
          '';
        };
      });
    };
}
