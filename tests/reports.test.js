process.env.JWT_SECRET = 'test_secret';
const request = require('supertest');
const app = require('../src/app');
const Employee = require('../src/models/Employee');
const { setupTestDB, teardownTestDB, clearCollections, issueTestToken } = require('./setup');

beforeAll(setupTestDB);
afterAll(teardownTestDB);
afterEach(clearCollections);

describe('Report APIs', () => {
  const hrToken = issueTestToken({ role: 'HR' });
  const adminToken = issueTestToken({ role: 'ADMIN' });
  const managerToken = issueTestToken({ role: 'MANAGER' });

  beforeEach(async () => {
    await Employee.create({
      employeeId: 'E1', firstName: 'A', lastName: 'A', email: 'a@x.com', department: 'Engineering', designation: 'Dev', dateOfJoining: new Date(), status: 'ACTIVE',
    });
  });

  test('GET /reports/company returns JSON by default', async () => {
    const res = await request(app).get('/api/v1/reports/company').set('Authorization', `Bearer ${hrToken}`);
    expect(res.status).toBe(200);
    expect(res.body.data.scope).toBe('COMPANY');
    expect(res.body.data.headcount.total).toBe(1);
  });

  test('GET /reports/company?format=pdf returns a PDF stream', async () => {
    const res = await request(app).get('/api/v1/reports/company?format=pdf').set('Authorization', `Bearer ${hrToken}`);
    expect(res.status).toBe(200);
    expect(res.headers['content-type']).toBe('application/pdf');
  });

  test('GET /reports/company?format=excel returns a workbook stream', async () => {
    const res = await request(app).get('/api/v1/reports/company?format=excel').set('Authorization', `Bearer ${hrToken}`);
    expect(res.status).toBe(200);
    expect(res.headers['content-type']).toContain('spreadsheetml');
  });

  test('GET /reports/department/:department scopes data to a department', async () => {
    const res = await request(app).get('/api/v1/reports/department/Engineering').set('Authorization', `Bearer ${managerToken}`);
    expect(res.status).toBe(200);
    expect(res.body.data.scope).toBe('Engineering');
  });

  test('GET /reports/executive is restricted to ADMIN', async () => {
    const hrAttempt = await request(app).get('/api/v1/reports/executive').set('Authorization', `Bearer ${hrToken}`);
    expect(hrAttempt.status).toBe(403);

    const adminAttempt = await request(app).get('/api/v1/reports/executive').set('Authorization', `Bearer ${adminToken}`);
    expect(adminAttempt.status).toBe(200);
  });
});
