const express = require('express');
const router = express.Router();

const { authenticate, authorize } = require('../middleware/auth');
const { listAuditLogs, getAuditLogById } = require('../controllers/audit/auditLog.controller');
const { listSystemActivity } = require('../controllers/audit/systemActivity.controller');
const { listLoginHistory } = require('../controllers/audit/loginHistory.controller');

// Audit data is restricted to HR and ADMIN roles only.
router.use(authenticate, authorize('HR', 'ADMIN'));

router.get('/logs', listAuditLogs);
router.get('/logs/:id', getAuditLogById);
router.get('/system-activity', listSystemActivity);
router.get('/login-history', listLoginHistory);

module.exports = router;
