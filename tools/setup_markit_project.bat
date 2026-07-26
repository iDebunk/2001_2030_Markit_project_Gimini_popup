@echo off
setlocal

echo Creating the main project directory...
mkdir markit-project
cd markit-project

REM --- 1. Setup for the Chrome Extension (Frontend: JavaScript/React) ---
echo.Setting up markit-extension (Markit1)...
mkdir markit-extension
cd markit-extension

REM Create core extension files
type nul > manifest.json
type nul > popup.html
type nul > popup.js
type nul > background.js

REM Create icons directory
mkdir icons
type nul > icons\icon16.png
type nul > icons\icon48.png
type nul > icons\icon128.png

REM If considering a React/framework setup, create placeholder files
mkdir src
type nul > src\App.js
type nul > src\index.js
mkdir src\components
type nul > src\components\BookmarkList.js
type nul > package.json
type nul > webpack.config.js
type nul > .gitignore

cd ..

REM --- 2. Setup for the Node.js Backend ---
echo.Setting up nodejs-backend...
mkdir nodejs-backend
cd nodejs-backend

type nul > app.js
mkdir routes
type nul > routes\bookmarkRoutes.js
mkdir services
type nul > services\googleSheetsApi.js
type nul > package.json

cd ..

REM --- 3. Setup for the Python Computation Service ---
echo.Setting up python-computation-service...
mkdir python-computation-service
cd python-computation-service

type nul > app.py
type nul > computation_logic.py
type nul > requirements.txt

cd ..

echo.Project structure created successfully in 'markit-project\'
pause