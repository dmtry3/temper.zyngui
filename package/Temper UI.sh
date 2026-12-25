#!/bin/bash
source "${ZYNTHIAN_DIR:-/zynthian}/zynthian-packages/zynpackage_lib.sh"

PACKAGE_TYPE="lv2_widget"
GITHUB="dmtry3/temper.zyngui"
VERSION=""
BUNDLE="temper.zyngui.lv2"

zynpackage_main "$@"
