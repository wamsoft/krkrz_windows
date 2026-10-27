# krkrz_windows — tools/krkrz_windows.py の薄いラッパー
#
#   make all        # build + stage + package
#   make build      # configure/build/install (本体・プラグイン・標準ツール)
#   make stage      # リリーサで exe を作り、パッケージフォルダを組み立てる
#   make package    # zip 化
#   make clean
#
# プロジェクトフォルダは環境変数 PROJECT_DIR (未設定ならこのリポジトリ = サンプル)。
# KRKRZ_BASE (krkrz_dev の親フォルダ) と VCPKG_ROOT が必要。build は Visual Studio の
# 開発者用シェルから実行する。

PYTHON ?= python
TOOL := $(PYTHON) $(dir $(abspath $(lastword $(MAKEFILE_LIST))))tools/krkrz_windows.py

.PHONY: all build stage package clean gen

all:
	$(TOOL) all

build:
	$(TOOL) build

stage:
	$(TOOL) stage

package:
	$(TOOL) package

gen:
	$(TOOL) gen

clean:
	$(TOOL) clean
