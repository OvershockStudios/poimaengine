@echo off
rem SPDX-License-Identifier: Apache-2.0
"%~dp0publisher-python\python.exe" -B -X utf8 "%~dp0lighting\bake.py" %*
exit /b %errorlevel%
