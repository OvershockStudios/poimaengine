@echo off
rem SPDX-License-Identifier: Apache-2.0
"%~dp0publisher-python\python.exe" -I -B -X utf8 "%~dp0hand\command.py" %*
exit /b %errorlevel%
