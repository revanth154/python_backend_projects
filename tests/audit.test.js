process.env.JWT_SECRET = 'test_secret';
const request = require('supertest');
const app = require('../src/app');
const AuditLog = require('../src/models/AuditLog');
const LoginHistory = require('../src/models/LoginHistory');
const SystemActivity = require('../src/models/SystemActivity');
const { recordAudit } = require('../src/middleware/auditLogger');
const { setupTestDB, teardownTestDB, clearCollections, issueTestToken } = require('./setup');

beforeAll(setupTestDB);
afterAll(teardownTestDB);
afterEach(clearCollections);

describe('Audit APIs', () => {
  const hrToken = issueTestToken({ role: 'HR' });

  test('recordAudit writes a CRUD audit entry', async () => {
    const fakeReq = { user: { id: '64f000000000000000000001', role: 'HR' }, ip: '127.0.0.1', headers: {} };
    await recordAudit({ req: fakeReq, action: 'UPDATE', module: 'Employee', entityId: '64f000000000000000000002', before: { status: 'ACTIVE' }, after: { status: 'RESIGNED' } });

    const logs = await AuditLog.find({});
    expect(logs.length).toBe(1);
    expect(logs[0].action).toBe('UPDATE');
    expect(logs[0].module).toBe('Employee');
  });

  test('GET /audit/logs returns paginated audit entries', async () => {
    await AuditLog.create({
      actor: '64f000000000000000000001', actorRole: 'HR', action: 'ROLE_CHANGE', module: 'Employee', entityId: '64f000000000000000000003',
    });

    const res = await request(app).get('/api/v1/audit/logs').set('Authorization', `Bearer ${hrToken}`);

    expect(res.status).toBe(200);
    expect(res.body.data.length).toBe(1);
    expect(res.body.meta.total).toBe(1);
  });

  test('GET /audit/login-history returns login events', async () => {
    await LoginHistory.create({ user: '64f000000000000000000001', event: 'LOGIN', ipAddress: '127.0.0.1' });

    const res = await request(app).get('/api/v1/audit/login-history').set('Authorization', `Bearer ${hrToken}`);

    expect(res.status).toBe(200);
    expect(res.body.data.length).toBe(1);
    expect(res.body.data[0].event).toBe('LOGIN');
  });

  test('GET /audit/system-activity returns system events', async () => {
    await SystemActivity.create({ eventType: 'JOB_RUN', source: 'PayrollCronJob', description: 'Nightly payroll sync completed', severity: 'INFO' });

    const res = await request(app).get('/api/v1/audit/system-activity').set('Authorization', `Bearer ${hrToken}`);

    expect(res.status).toBe(200);
    expect(res.body.data.length).toBe(1);
  });

  test('Non HR/ADMIN roles cannot access audit endpoints', async () => {
    const managerToken = issueTestToken({ role: 'MANAGER' });
    const res = await request(app).get('/api/v1/audit/logs').set('Authorization', `Bearer ${managerToken}`);
    expect(res.status).toBe(403);
  });
});
