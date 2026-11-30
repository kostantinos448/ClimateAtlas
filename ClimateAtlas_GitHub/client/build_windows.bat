@echo off
cd /d "%~dp0"
py -m PyInstaller --noconfirm --onedir --windowed --name ClimateAtlas --icon icon.ico --add-data "mainwindow.ui;." --add-data "map.html;." --add-data "style.qss;." --add-data "light.qss;." --add-data "logo.png;." --add-data "emblem.png;." --add-data "icon.ico;." client_qt.py
