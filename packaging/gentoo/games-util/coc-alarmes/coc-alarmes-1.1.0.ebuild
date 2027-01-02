EAPI=8

PYTHON_COMPAT=( python3_{11..13} )
inherit python-single-r1 xdg

DESCRIPTION="Unofficial Clash of Clans fan tool: upgrade end times to Android phone alarms"
HOMEPAGE="https://github.com/glime32/coc-alarmes"
SRC_URI="https://github.com/glime32/coc-alarmes/releases/download/v${PV}/${P}-src.tar.gz"

LICENSE="MIT OFL-1.1"
SLOT="0"
KEYWORDS="~amd64 ~arm64"
REQUIRED_USE="${PYTHON_REQUIRED_USE}"

RDEPEND="${PYTHON_DEPS}
	$(python_gen_cond_dep '
		dev-python/pyqt6[gui,widgets,network,svg,${PYTHON_USEDEP}]
		dev-python/pillow[${PYTHON_USEDEP}]
		dev-python/numpy[${PYTHON_USEDEP}]
		dev-python/zstandard[${PYTHON_USEDEP}]
	')
	dev-util/android-tools
	app-mobilephone/scrcpy"

src_install() {
	DESTDIR="${D}" PREFIX="${EPREFIX}/usr" PYTHON="${EPREFIX}/usr/bin/${EPYTHON}" \
		sh packaging/common/install.sh || die
	python_optimize "${ED}/usr/share/coc-alarmes"
}
