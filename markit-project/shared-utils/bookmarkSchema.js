// bookmarkSchema.js
// Standard bookmark object structure used across the extension and backend

const BookmarkSchema = {
  id: '',             // Chrome bookmark ID
  title: '',          // Name of the bookmark
  url: '',            // URL of the bookmark
  parentId: '',       // ID of parent folder
  dateAdded: 0,       // Timestamp
  folder: false,      // true if it's a folder
};

module.exports = BookmarkSchema;
