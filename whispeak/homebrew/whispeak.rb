class Whispeak < Formula
  include Language::Python::Virtualenv

  desc "Dead-simple text-to-speech from clipboard using OpenAI TTS"
  homepage "https://github.com/kanielrkirby/whispeak"
  url "https://github.com/kanielrkirby/whispeak/archive/refs/tags/v0.1.0.tar.gz"
  sha256 "" # Will be filled by CI
  license "MIT"
  head "https://github.com/kanielrkirby/whispeak.git", branch: "main"

  depends_on "python@3.12"
  depends_on "portaudio"

  def install
    virtualenv_install_with_resources
  end

  test do
    assert_predicate bin/"whispeak", :exist?
  end
end
