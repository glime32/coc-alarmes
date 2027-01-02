Name:           coc-alarmes
Version:        1.1.0
Release:        1%{?dist}
Summary:        Unofficial Clash of Clans fan tool: upgrade end times to phone alarms
License:        MIT
URL:            https://github.com/glime32/coc-alarmes
Source0:        %{url}/releases/download/v%{version}/%{name}-%{version}-src.tar.gz
BuildArch:      noarch

Requires:       python3
Requires:       android-tools
%if 0%{?suse_version}
Requires:       python3-PyQt6
Requires:       python3-Pillow
%else
Requires:       python3-pyqt6
Requires:       python3-pillow
%endif
Requires:       python3-numpy
Requires:       python3-zstandard
Recommends:     scrcpy

%description
Reads the running upgrades of a Clash of Clans village from the game's data export on an Android phone and
turns each one into a phone alarm or a calendar reminder. The interface is in French.
Unofficial fan tool, not affiliated with or endorsed by Supercell.

%prep
%autosetup

%build

%install
DESTDIR=%{buildroot} PREFIX=%{_prefix} sh packaging/common/install.sh

%files
%license %{_datadir}/licenses/%{name}/LICENSE
%{_bindir}/%{name}
%{_datadir}/%{name}/
%{_datadir}/applications/%{name}.desktop
%{_datadir}/icons/hicolor/256x256/apps/%{name}.png
%{_datadir}/metainfo/io.github.glime32.coc_alarmes.metainfo.xml
%if 0%{?suse_version}
%dir %{_datadir}/licenses
%dir %{_datadir}/licenses/%{name}
%dir %{_datadir}/metainfo
%dir %{_datadir}/icons/hicolor
%dir %{_datadir}/icons/hicolor/256x256
%dir %{_datadir}/icons/hicolor/256x256/apps
%endif

%changelog
* Sat Jan 02 2027 glime32 <205535516+glime32@users.noreply.github.com> - 1.1.0-1
- First package
