process.env.JWT_SECRET = 'test_secret';
const request = require('supertest');
const app = require('../src/app');
const Employee = require('../src/models/Employee');
const Attendance = require('../src/models/Attendance');
const Asset = require('../src/models/Asset');
const { setupTestDB, teardownTestDB, clearCollections, issueTestToken } = require('./setup');

beforeAll(setupTestDB);
afterAll(teardownTestDB);
afterEach(clearCollections);

describe('Dashboard APIs', () => {
  const token = issueTestToken({ role: 'ADMIN' });

  test('GET /dashboard/employee returns headcount metrics', async () => {
    await Employee.create([
      { employeeId: 'E1', firstName: 'A', lastName: 'A', email: 'a@x.com', department: 'Engineering', designation: 'Dev', dateOfJoining: new Date(), status: 'ACTIVE' },
      { employeeId: 'E2', firstName: 'B', lastName: 'B', email: 'b@x.com', department: 'Sales', designation: 'Rep', dateOfJoining: new Date('2020-01-01'), status: 'RESIGNED', dateOfResignation: new Date() },
    ]);

    const res = await request(app).get('/api/v1/dashboard/employee').set('Authorization', `Bearer ${token}`);

    expect(res.status).toBe(200);
    expect(res.body.success).toBe(true);
    expect(res.body.data.totalEmployees).toBe(2);
    expect(res.body.data.activeEmployees).toBe(1);
  });

  test('GET /dashboard/attendance returns status breakdown', async () => {
    const emp = await Employee.create({
      employeeId: 'E3', firstName: 'C', lastName: 'C', email: 'c@x.com', department: 'Engineering', designation: 'Dev', dateOfJoining: new Date(), status: 'ACTIVE',
    });
    await Attendance.create({ employee: emp._id, date: new Date(), status: 'PRESENT', department: 'Engineering' });

    const res = await request(app).get('/api/v1/dashboard/attendance').set('Authorization', `Bearer ${token}`);

    expect(res.status).toBe(200);
    expect(res.body.data.present).toBe(1);
  });

  test('GET /dashboard/asset returns asset status counts', async () => {
    await Asset.create([
      { assetTag: 'A1', name: 'Laptop', category: 'IT', status: 'AVAILABLE' },
      { assetTag: 'A2', name: 'Laptop', category: 'IT', status: 'ASSIGNED' },
    ]);

    const res = await request(app).get('/api/v1/dashboard/asset').set('Authorization', `Bearer ${token}`);

    expect(res.status).toBe(200);
    expect(res.body.data.availableAssets).toBe(1);
    expect(res.body.data.assignedAssets).toBe(1);
  });

  test('Dashboard route rejects requests without a token', async () => {
    const res = await request(app).get('/api/v1/dashboard/employee');
    expect(res.status).toBe(401);
  });

  test('Dashboard route enforces role-based access', async () => {
    const candidateToken = issueTestToken({ role: 'CANDIDATE' });
    const res = await request(app).get('/api/v1/dashboard/payroll').set('Authorization', `Bearer ${candidateToken}`);
    expect(res.status).toBe(403);
  });
});
