const mongoose = require('mongoose');
const { MongoMemoryServer } = require('mongodb-memory-server');
const jwt = require('jsonwebtoken');

let mongoServer;

async function setupTestDB() {
  mongoServer = await MongoMemoryServer.create();
  const uri = mongoServer.getUri();
  await mongoose.connect(uri);
}

async function teardownTestDB() {
  await mongoose.connection.dropDatabase();
  await mongoose.connection.close();
  await mongoServer.stop();
}

async function clearCollections() {
  const collections = mongoose.connection.collections;
  for (const key in collections) {
    await collections[key].deleteMany({});
  }
}

function issueTestToken({ id = '64f000000000000000000001', role = 'ADMIN' } = {}) {
  return jwt.sign({ id, role }, process.env.JWT_SECRET || 'dev_secret', { expiresIn: '1h' });
}

module.exports = { setupTestDB, teardownTestDB, clearCollections, issueTestToken };
