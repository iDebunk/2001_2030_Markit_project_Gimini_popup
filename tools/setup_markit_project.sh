#!/bin/bash

# Create the main project directory
mkdir markit-project
cd markit-project

# --- 1. Setup for the Chrome Extension (Frontend: JavaScript/React) ---
echo "Setting up markit-extension (Markit1)..."
mkdir markit-extension
cd markit-extension

# Create core extension files
touch manifest.json
touch popup.html
touch popup.js
touch background.js

# Create icons directory
mkdir icons
touch icons/icon16.png
touch icons/icon48.png
touch icons/icon128.png

# If considering a React/framework setup, create placeholder files
mkdir src
touch src/App.js
touch src/index.js
mkdir src/components
touch src/components/BookmarkList.js
touch package.json
touch webpack.config.js
touch .gitignore

cd .. # Go back to markit-project root

# --- 2. Setup for the Node.js Backend ---
echo "Setting up nodejs-backend..."
mkdir nodejs-backend
cd nodejs-backend

touch app.js
mkdir routes
touch routes/bookmarkRoutes.js
mkdir services
touch services/googleSheetsApi.js
touch package.json

cd .. # Go back to markit-project root

# --- 3. Setup for the Python Computation Service ---
echo "Setting up python-computation-service..."
mkdir python-computation-service
cd python-computation-service

touch app.py
touch computation_logic.py
touch requirements.txt

cd .. # Go back to markit-project root

echo "Project structure created successfully in 'markit-project/'."