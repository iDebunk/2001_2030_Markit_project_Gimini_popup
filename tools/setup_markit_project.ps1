# Create the main project directory
New-Item -ItemType Directory -Name "markit-project"
Set-Location "markit-project"

# --- 1. Setup for the Chrome Extension (Frontend: JavaScript/React) ---
Write-Host "Setting up markit-extension (Markit1)..."
New-Item -ItemType Directory -Name "markit-extension"
Set-Location "markit-extension"

# Create core extension files
New-Item -ItemType File -Name "manifest.json"
New-Item -ItemType File -Name "popup.html"
New-Item -ItemType File -Name "popup.js"
New-Item -ItemType File -Name "background.js"

# Create icons directory
New-Item -ItemType Directory -Name "icons"
New-Item -ItemType File -Name "icons/icon16.png"
New-Item -ItemType File -Name "icons/icon48.png"
New-Item -ItemType File -Name "icons/icon128.png"

# If considering a React/framework setup, create placeholder files
New-Item -ItemType Directory -Name "src"
New-Item -ItemType File -Name "src/App.js"
New-Item -ItemType File -Name "src/index.js"
New-Item -ItemType Directory -Name "src/components"
New-Item -ItemType File -Name "src/components/BookmarkList.js"
New-Item -ItemType File -Name "package.json"
New-Item -ItemType File -Name "webpack.config.js"
New-Item -ItemType File -Name ".gitignore"

Set-Location .. # Go back to markit-project root

# --- 2. Setup for the Node.js Backend ---
Write-Host "Setting up nodejs-backend..."
New-Item -ItemType Directory -Name "nodejs-backend"
Set-Location "nodejs-backend"

New-Item -ItemType File -Name "app.js"
New-Item -ItemType Directory -Name "routes"
New-Item -ItemType File -Name "routes/bookmarkRoutes.js"
New-Item -ItemType Directory -Name "services"
New-Item -ItemType File -Name "services/googleSheetsApi.js"
New-Item -ItemType File -Name "package.json"

Set-Location .. # Go back to markit-project root

# --- 3. Setup for the Python Computation Service ---
Write-Host "Setting up python-computation-service..."
New-Item -ItemType Directory -Name "python-computation-service"
Set-Location "python-computation-service"

New-Item -ItemType File -Name "app.py"
New-Item -ItemType File -Name "computation_logic.py"
New-Item -ItemType File -Name "requirements.txt"

Set-Location .. # Go back to markit-project root

Write-Host "Project structure created successfully in 'markit-project/'."