// nodejs-backend/routes/excelRoutes.js
const express = require('express');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs/promises'); // Use promises for async file operations

const router = express.Router();

// nodejs-backend/routes/excelRoutes.js
const getPythonScriptPath = (scriptName) => {
    console.log('__dirname in excelRoutes.js:', __dirname); // ENSURE THIS IS HERE
    return path.join(__dirname, '..', '..','..', 'excel-sync-agent', scriptName);
};

// Route for converting Excel file to Chrome-compatible HTML
router.post('/to-html', async (req, res) => {
    // Add these lines at the very beginning of the route handler
    console.log('--- Incoming Excel Data Check ---');
    console.log('Received req.body type:', typeof req.body);
    console.log('Received req.body is instance of Buffer:', req.body instanceof Buffer);
    console.log('Received req.body length (bytes):', req.body ? req.body.length : 'N/A');

    if (!req.body || req.body.length === 0) {
        return res.status(400).json({ status: 'error', message: 'No Excel file content received.' });
    }

    const excelBuffer = req.body; // This is the raw binary content of the Excel file
    const tempExcelPath = path.join(__dirname, '..', 'temp', `upload_${Date.now()}.xlsx`); // Temporary file for Python

    try {
        await fs.writeFile(tempExcelPath, excelBuffer); // Write the buffer to a temporary file

        // Add these lines right after await fs.writeFile(tempExcelPath, excelBuffer);
            console.log('Temporary Excel file written to:', tempExcelPath);
            // Verify file size after writing
            const stats = await fs.stat(tempExcelPath);
            console.log('Temporary Excel file size on disk:', stats.size, 'bytes');

            // Rudimentary check for XLSX signature (PK\x03\x04 are the first bytes of a zip file)
            const writtenFileContent = await fs.readFile(tempExcelPath);
            if (writtenFileContent.length > 4 && writtenFileContent.toString('hex', 0, 4) === '504b0304') {
                console.log('Temporary file starts with PK\\x03\\x04 (likely a valid XLSX/ZIP format).');
            } else {
                console.warn('Temporary file does NOT start with PK\\x03\\x04. It might not be a valid XLSX.');
            }

        const pythonScript = getPythonScriptPath('excel_to_html_chrome_compatible_v3.py'); // here is the strong python script

        
        console.log('Attempting to execute Python script at path:', pythonScript); // ADD THIS LINE
        console.log('Does this path exist?', await fs.access(pythonScript).then(() => 'Yes').catch(() => 'No')); // ADD THIS LINE TOO for verification
        // Execute the Python script
        const pythonProcess = spawn('python', [pythonScript, tempExcelPath]); // Pass temp file path as argument

        let htmlOutput = '';
        let pythonErrors = '';

        // Capture stdout (HTML content)
        pythonProcess.stdout.on('data', (data) => {
            htmlOutput += data.toString('utf8'); // Assuming UTF-8 for HTML
        });

        // Capture stderr (Python errors/logs)
        pythonProcess.stderr.on('data', (data) => {
            pythonErrors += data.toString('utf8');
        });

        // Handle process close
        pythonProcess.on('close', async (code) => {
            // Clean up the temporary Excel file
            await fs.unlink(tempExcelPath);

            if (code !== 0) {
                console.error(`Python script exited with code ${code}. Errors: \n${pythonErrors}`);
                return res.status(500).json({
                    status: 'error',
                    message: 'Excel to HTML conversion failed in Python script.',
                    details: pythonErrors
                });
            }

            // Successfully got HTML, send it back to the client
            res.json({ status: 'success', htmlContent: htmlOutput });
        });

        // Handle process error (e.g., python not found)
        pythonProcess.on('error', (err) => {
            console.error('Failed to start Python subprocess:', err);
            res.status(500).json({ status: 'error', message: 'Failed to start Python conversion process.', details: err.message });
        });

    } catch (error) {
        console.error('Server error during Excel to HTML process:', error);
        res.status(500).json({ status: 'error', message: 'Internal server error.', details: error.message });
    }
});

// Add other routes here for html/to-excel, cloud sync, etc.

module.exports = router;