// nodejs-backend/routes/bookmarkRoutes.js
const express = require('express');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs/promises'); // Use promises for async file operations

const router = express.Router();

const getPythonScriptPath = (scriptName) => {
    console.log('__dirname in bookmarkRoutes.js:', __dirname);
    // Adjust this path based on your exact directory structure
    // If excel-sync-agent is a sibling of nodejs-backend:
    return path.join(__dirname, '..', '..', 'excel-sync-agent', scriptName);
    // If excel-sync-agent is inside markit-project at the same level as nodejs-backend
    // You might need to go up fewer levels or adjust:
    // return path.join(__dirname, '..', '..', 'markit-project', 'excel-sync-agent', scriptName);
};

// Route for converting Chrome-compatible HTML bookmark file to Excel
router.post('/to-excel', async (req, res) => {
    console.log('--- Incoming HTML Data Check for Excel Conversion ---');
    console.log('Received req.body type:', typeof req.body);
    console.log('Received req.body is instance of Buffer:', req.body instanceof Buffer);
    console.log('Received req.body length (bytes):', req.body ? req.body.length : 'N/A');

    if (!req.body || req.body.length === 0) {
        return res.status(400).json({ status: 'error', message: 'No HTML file content received.' });
    }

    const htmlBuffer = req.body; // This is the raw binary content of the HTML file
    const tempHtmlPath = path.join(__dirname, '..', 'temp', `upload_html_${Date.now()}.html`); // Temporary file for Python input
    const outputExcelPath = path.join(__dirname, '..', 'temp', `bookmarks_exported_${Date.now()}.xlsx`); // Temporary file for Python output

    try {
        await fs.writeFile(tempHtmlPath, htmlBuffer); // Write the buffer to a temporary .html file

        console.log('Temporary HTML file written to:', tempHtmlPath);
        console.log('Expected Excel output file will be at:', outputExcelPath);

        const pythonScript = getPythonScriptPath('html_to_excel_chrome_compatible.py'); // Your new Python script

        console.log('Attempting to execute Python script at path:', pythonScript);
        console.log('Does this path exist?', await fs.access(pythonScript).then(() => 'Yes').catch(() => 'No'));

        // Execute the Python script, passing input HTML and output Excel paths
        const pythonProcess = spawn('python', [pythonScript, tempHtmlPath, outputExcelPath]);

        let pythonStdout = ''; // For any non-error messages from Python's stdout
        let pythonErrors = ''; // For Python errors/logs from stderr

        // Capture stdout (Python success messages, if any)
        pythonProcess.stdout.on('data', (data) => {
            pythonStdout += data.toString('utf8');
        });

        // Capture stderr (Python errors/logs)
        pythonProcess.stderr.on('data', (data) => {
            pythonErrors += data.toString('utf8');
        });

        // Handle process close
        pythonProcess.on('close', async (code) => {
            // Clean up the temporary input HTML file
            await fs.unlink(tempHtmlPath);

            if (code !== 0) {
                console.error(`Python script exited with code ${code}. Errors: \n${pythonErrors}`);
                // Clean up output excel too if error
                if (await fs.access(outputExcelPath).then(() => true).catch(() => false)) {
                     await fs.unlink(outputExcelPath);
                }
                return res.status(500).json({
                    status: 'error',
                    message: 'HTML to Excel conversion failed in Python script.',
                    details: pythonErrors
                });
            }

            // Successfully got Excel, read the generated file and send it back to the client
            try {
                const excelBuffer = await fs.readFile(outputExcelPath); // Read the generated Excel file
                await fs.unlink(outputExcelPath); // Clean up the temporary output Excel file

                // Set appropriate headers for file download
                res.writeHead(200, {
                    'Content-Type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                    'Content-Disposition': 'attachment; filename="bookmarks.xlsx"',
                    'Content-Length': excelBuffer.length
                });
                res.end(excelBuffer); // Send the Excel buffer as the response
                console.log(`Successfully sent Excel file: bookmarks.xlsx (size: ${excelBuffer.length} bytes)`);

            } catch (readError) {
                console.error('Error reading or sending generated Excel file:', readError);
                return res.status(500).json({
                    status: 'error',
                    message: 'Failed to read or send generated Excel file.',
                    details: readError.message
                });
            }
        });

        // Handle process error (e.g., python not found)
        pythonProcess.on('error', (err) => {
            console.error('Failed to start Python subprocess:', err);
            res.status(500).json({ status: 'error', message: 'Failed to start Python conversion process.', details: err.message });
        });

    } catch (error) {
        console.error('Server error during HTML to Excel process:', error);
        res.status(500).json({ status: 'error', message: 'Internal server error.', details: error.message });
    }
});

module.exports = router;