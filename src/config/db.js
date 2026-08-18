const mongoose = require('mongoose');

/**
 * Establishes connection to MongoDB using the URI defined in environment
 * variables. Fails fast (process exit) if the connection cannot be
 * established, so orchestration/health checks surface the issue quickly.
 */
async function connectDB() {
  const uri = process.env.MONGO_URI || 'mongodb://localhost:27017/hrms_dashboard_analytics';

  try {
    await mongoose.connect(uri, {
      autoIndex: process.env.NODE_ENV !== 'production',
    });
    console.log(`[DB] Connected to MongoDB at ${uri}`);
  } catch (err) {
    console.error('[DB] Connection failed:', err.message);
    process.exit(1);
  }
}

module.exports = connectDB;
