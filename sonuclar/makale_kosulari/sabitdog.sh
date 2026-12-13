#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# v1 tekrarı (makale adım 4) bitince v0 kontrol noktalarını sabit doğrulama kümesinde ölçer.
set -e
M=$HOME/odak/makale_kosulari
while [ ! -f $M/adim4.tamam ]; do sleep 120; done
cd $M
$HOME/odak/.venv/bin/python sabit_dogrulama.py > sabit_dogrulama.log 2>&1
