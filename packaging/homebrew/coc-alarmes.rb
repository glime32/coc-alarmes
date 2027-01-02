class CocAlarmes < Formula
  desc "Unofficial Clash of Clans fan tool: upgrade end times to Android phone alarms"
  homepage "https://github.com/glime32/coc-alarmes"
  url "https://github.com/glime32/coc-alarmes/releases/download/v1.1.0/coc-alarmes-1.1.0-src.tar.gz"
  sha256 "84be68d0ebcfc6424c1c74469db8d41e82eeaf52b6bc203a4f4d397b5741724d"
  license "MIT"

  depends_on "pyqt"
  depends_on "python@3.13"
  depends_on "scrcpy"

  def install
    libexec.install Dir["*"]
    python = Formula["python@3.13"].opt_bin/"python3.13"
    system python, "-m", "venv", "--system-site-packages", libexec/"venv"
    system libexec/"venv/bin/pip", "install", "pillow", "numpy", "zstandard"
    (bin/"coc-alarmes").write <<~EOS
      #!/bin/sh
      exec "#{libexec}/venv/bin/python" "#{libexec}/app.py" "$@"
    EOS
  end

  def caveats
    <<~EOS
      adb is needed too: brew install --cask android-platform-tools (macOS), or your distribution's package.
    EOS
  end

  test do
    system libexec/"venv/bin/python", "-c", "import PyQt6, PIL, numpy, zstandard"
  end
end
