// app.js - Node.js Backend Server
const express = require('express');
const multer = require('multer');
const path = require('path');
const fs = require('fs');
const { spawn } = require('child_process');

const app = express();
const port = 3000;

// --- Server Start and Base Directory ---
console.log(`\n--- Server Initialization ---`);
console.log(`Server starting from directory: ${__dirname}`);

// Setup Multer for file uploads
const tempDir = path.join(__dirname, 'temp');
console.log(`Multer temporary file directory (tempDir): ${tempDir}`);

if (!fs.existsSync(tempDir)) {
    console.log(`Creating temporary directory: ${tempDir}`);
    fs.mkdirSync(tempDir);
} else {
    console.log(`Temporary directory already exists: ${tempDir}`);
}

const storage = multer.diskStorage({
    destination: function (req, file, cb) {
        console.log(`Multer: Setting destination for file "${file.originalname}" to: ${tempDir}`);
        cb(null, tempDir);
    },
    filename: function (req, file, cb) {
        const uniqueSuffix = Date.now() + '_' + Math.round(Math.random() * 1E9);
        const originalExtension = path.extname(file.originalname);
        const filename = file.fieldname + '_' + uniqueSuffix + originalExtension;
        console.log(`Multer: Generating filename for "${file.originalname}": ${filename}`);
        cb(null, filename);
    }
});
const upload = multer({ storage: storage });

app.use(express.json()); // For parsing application/json
app.use(express.urlencoded({ extended: true })); // For parsing application/x-www-form-urlencoded

// Enable CORS for development (important for browser extensions)
app.use((req, res, next) => {
    res.header('Access-Control-Allow-Origin', '*'); // Allow all origins for development
    res.header('Access-Control-Allow-Headers', 'Origin, X-Requested-With, Content-Type, Accept, X-File-Name'); // Ensure X-File-Name is allowed
    res.header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS'); // Allow POST and GET
    console.log(`CORS: Incoming request from Origin: ${req.headers.origin || 'N/A'}`);
    next();
});

// Helper function to delete files
const deleteFile = (filePath, description) => {
    console.log(`${description}: Attempting to delete file: ${filePath}`);
    fs.unlink(filePath, (err) => {
        if (err) {
            console.error(`${description}: Failed to delete temp file:`, err);
        } else {
            console.log(`${description}: Successfully deleted temp file: ${filePath}`);
        }
    });
};

// --- API Endpoint: HTML to Excel Conversion ---
// This endpoint now sends the Excel file content as a Blob in the response body.
app.post('/api/html/to-excel', upload.single('htmlFile'), (req, res) => {
    console.log('\n--- Received request for /api/html/to-excel ---');
    console.log('HTML to Excel: req.file object:', req.file);

    if (!req.file) {
        console.error('HTML to Excel: Error: No HTML file uploaded or Multer failed to process it.');
        return res.status(400).json({ status: 'error', message: 'No HTML file uploaded.' });
    }

    const inputHtmlFilePath = req.file.path;
    const outputExcelFileName = 'markit_bookmarks_structured.xlsx'; // Consistent filename for the client
    const outputExcelFilePath = path.join(tempDir, `output_excel_${Date.now()}_${outputExcelFileName}`);

    console.log(`HTML to Excel: Saved temporary HTML file to: ${inputHtmlFilePath}`);
    console.log(`HTML to Excel: Output Excel file will be: ${outputExcelFilePath}`);

    const pythonScriptPath = path.join(__dirname, '..', '..', 'excel-sync-agent', 'html_to_excel_chrome_compatible.py');
    console.log(`HTML to Excel: Constructed Python script path: ${pythonScriptPath}`);
    console.log(`HTML to Excel: Checking if Python script exists: ${fs.existsSync(pythonScriptPath) ? 'YES' : 'NO'}`);

    console.log(`HTML to Excel: Executing Python script: ${pythonScriptPath}`);
    console.log(`HTML to Excel: Python arguments: [${inputHtmlFilePath}, ${outputExcelFilePath}]`);
    const pythonProcess = spawn('python', [pythonScriptPath, inputHtmlFilePath, outputExcelFilePath]);

    let scriptStdout = '';
    let scriptStderr = '';

    pythonProcess.stdout.on('data', (data) => {
        scriptStdout += data.toString();
    });

    pythonProcess.stderr.on('data', (data) => {
        scriptStderr += data.toString();
    });

    pythonProcess.on('close', (code) => {
        console.log(`HTML to Excel: Python script exited with code ${code}`);
        console.log(`HTML to Excel: Python stdout (full):\n${scriptStdout}`);
        console.log(`HTML to Excel: Python stderr (full):\n${scriptStderr}`);

        // Clean up input HTML file immediately
        deleteFile(inputHtmlFilePath, 'HTML to Excel: Input HTML cleanup');

        if (code === 0 && fs.existsSync(outputExcelFilePath)) {
            console.log(`HTML to Excel: Output Excel file exists at: ${outputExcelFilePath}`);

            // --- CRITICAL CHANGE: Read the file and send its content as a Blob ---
            fs.readFile(outputExcelFilePath, (err, data) => {
                if (err) {
                    console.error('HTML to Excel: Error reading output Excel file:', err);
                    deleteFile(outputExcelFilePath, 'HTML to Excel: Output Excel cleanup (read error)');
                    return res.status(500).json({ status: 'error', message: 'Error reading generated Excel file.' });
                }

                // Set correct headers for the Excel Blob response
                res.writeHead(200, {
                    'Content-Type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                    // This header is good for context, but the extension will manage the download
                    'Content-Disposition': `attachment; filename="${outputExcelFileName}"`,
                    'Content-Length': data.length
                });
                res.end(data); // Send the raw binary data of the Excel file

                console.log(`HTML to Excel: Sent Excel file content as Blob for: ${outputExcelFileName}`);
                // Clean up output Excel file after sending it
                deleteFile(outputExcelFilePath, 'HTML to Excel: Output Excel cleanup (after sending)');
            });
            // --- END CRITICAL CHANGE ---

        } else {
            const errorMessage = `HTML-to-Excel script failed: ${scriptStderr || 'No Excel output or script error.'}`;
            console.error(`HTML to Excel: Error during conversion process: ${errorMessage}`);
            // Attempt to delete output Excel file on error (if it was created)
            if (fs.existsSync(outputExcelFilePath)) {
                deleteFile(outputExcelFilePath, 'HTML to Excel: Failed to delete temp Excel (on conversion error)');
            } else {
                console.log('HTML to Excel: No output Excel file found to delete on conversion error.');
            }
            res.status(500).json({ status: 'error', message: `Backend HTML to Excel conversion failed with status ${code}: ${errorMessage}` });
        }
    });

    pythonProcess.on('error', (err) => {
        console.error('HTML to Excel: Failed to start Python script process:', err);
        deleteFile(inputHtmlFilePath, 'HTML to Excel: Input HTML cleanup (process error)');
        res.status(500).json({ status: 'error', message: `Backend HTML to Excel conversion failed: Failed to start Python process: ${err.message}` });
    });
});


// --- API Endpoint: Excel to HTML Conversion ---
// This endpoint sends JSON with the HTML content, which is already correctly handled by apiService.js
app.post('/api/excel/to-html', upload.single('excelFile'), (req, res) => {
    console.log('\n--- Received request for /api/excel/to-html ---');
    console.log('Excel to HTML: req.file object:', req.file);

    if (!req.file) {
        console.error('Excel to HTML: Error: No Excel file uploaded or Multer failed to process it.');
        return res.status(400).json({ status: 'error', message: 'No Excel file uploaded.' });
    }

    const inputExcelFilePath = req.file.path;
    console.log(`Excel to HTML: Saved temporary Excel file to: ${inputExcelFilePath}`);
    console.log(`Excel to HTML: Checking if input Excel file exists: ${fs.existsSync(inputExcelFilePath) ? 'YES' : 'NO'}`);

    const excelToHtmlScriptPath = path.join(__dirname, '..', '..', 'excel-sync-agent', 'excel_to_html_chrome_compatible_v3.py');
    console.log(`Excel to HTML: Constructed Excel-to-HTML script path: ${excelToHtmlScriptPath}`);
    console.log(`Excel to HTML: Checking if Excel-to-HTML script exists: ${fs.existsSync(excelToHtmlScriptPath) ? 'YES' : 'NO'}`);

    console.log(`Excel to HTML: Executing Excel-to-HTML script: ${excelToHtmlScriptPath}`);
    console.log(`Excel to HTML: Python arguments: [${inputExcelFilePath}]`);
    const pythonProcess = spawn('python', [excelToHtmlScriptPath, inputExcelFilePath]);

    let htmlOutput = '';
    let scriptStderr = '';

    pythonProcess.stdout.on('data', (data) => {
        htmlOutput += data.toString();
    });

    pythonProcess.stderr.on('data', (data) => {
        scriptStderr += data.toString();
    });

    pythonProcess.on('close', (code) => {
        console.log(`Excel to HTML: Excel-to-HTML script exited with code ${code}`);
        console.log(`Excel to HTML: Excel-to-HTML stdout (partial):\n${htmlOutput.substring(0, 500)}...`);
        console.log(`Excel to HTML: Excel-to-HTML stdout length: ${htmlOutput.length}`);
        console.log(`Excel to HTML: Excel-to-HTML stderr (full):\n${scriptStderr}`);

        // Clean up input Excel file
        deleteFile(inputExcelFilePath, 'Excel to HTML: Input Excel cleanup');

        if (code === 0 && htmlOutput.length > 0) {
            console.log('Excel to HTML: Conversion successful, sending HTML content.');
            res.status(200).json({
                status: 'success',
                message: 'Excel converted to HTML successfully.',
                htmlContent: htmlOutput
            });
        } else {
            const errorMessage = `Excel-to-HTML script failed: ${scriptStderr || 'No HTML output or script error.'}`;
            console.error(`Excel to HTML: Error during conversion process: ${errorMessage}`);
            res.status(500).json({ status: 'error', message: `Backend Excel to HTML conversion failed with status ${code}: ${errorMessage}` });
        }
    });

    pythonProcess.on('error', (err) => {
        console.error('Excel to HTML: Failed to start Python script process:', err);
        console.error(`Excel to HTML: Ensure 'python' is in your PATH and script at ${excelToHtmlScriptPath} is executable.`);
        deleteFile(inputExcelFilePath, 'Excel to HTML: Input Excel cleanup (process error)');
        res.status(500).json({ status: 'error', message: `Backend Excel to HTML conversion failed: Failed to start Python process: ${err.message}` });
    });
});

// Start the server
app.listen(port, () => {
    console.log(`\nBackend server listening at http://localhost:${port}`);
    console.log(`Open your browser to http://localhost:${port} to see if server is responding.`);
});

// --- Global Error Handler (Express middleware) ---
app.use((err, req, res, next) => {
    console.error('\n--- Unhandled Error Caught by Express Middleware ---');
    console.error('Error stack:', err.stack);
    console.error('Error message:', err.message);
    if (err instanceof multer.MulterError) {
        console.error('Multer Error Details:');
        console.error('   Code:', err.code);
        console.error('   Field:', err.field);
        return res.status(400).json({
            status: 'error',
            message: `File upload error: ${err.code} - ${err.message}`
        });
    }
    res.status(500).json({ status: 'error', message: 'An unexpected server error occurred.' });
});