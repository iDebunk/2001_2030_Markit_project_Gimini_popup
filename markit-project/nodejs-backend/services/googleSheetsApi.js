// services/googleSheetsApi.js
const { google } = require('googleapis');
const fs = require('fs');

const SCOPES = ['https://www.googleapis.com/auth/spreadsheets'];
const CREDENTIALS_PATH = 'credentials.json'; // Add this file manually from Google Cloud Console

function authorize() {
  const credentials = JSON.parse(fs.readFileSync(CREDENTIALS_PATH));
  const { client_email, private_key } = credentials;

  const auth = new google.auth.JWT(
    client_email,
    null,
    private_key,
    SCOPES
  );

  return auth;
}

async function writeBookmarksToSheet(spreadsheetId, range, bookmarks) {
  const auth = authorize();
  const sheets = google.sheets({ version: 'v4', auth });

  const values = bookmarks.map(b => [b.title, b.url]);

  await sheets.spreadsheets.values.update({
    spreadsheetId,
    range,
    valueInputOption: 'RAW',
    requestBody: { values }
  });

  console.log('Bookmarks written to Google Sheet.');
}

module.exports = { writeBookmarksToSheet };
