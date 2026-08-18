const express = require('express');
const router = express.Router();

const { authenticate, authorize } = require('../middleware/auth');
const { getEmployeeDashboard } = require('../controllers/dashboard/employeeDashboard.controller');
const { getAttendanceDashboard } = require('../controllers/dashboard/attendanceDashboard.controller');
const { getPayrollDashboard } = require('../controllers/dashboard/payrollDashboard.controller');
const { getRecruitmentDashboard } = require('../controllers/dashboard/recruitmentDashboard.controller');
const { getLeaveDashboard } = require('../controllers/dashboard/leaveDashboard.controller');
const { getPerformanceDashboard } = require('../controllers/dashboard/performanceDashboard.controller');
const { getAssetDashboard } = require('../controllers/dashboard/assetDashboard.controller');

const HR_ADMIN_MANAGER = ['HR', 'ADMIN', 'MANAGER'];
const HR_ADMIN_PAYROLL = ['HR', 'ADMIN', 'PAYROLL'];

router.use(authenticate);

router.get('/employee', authorize(...HR_ADMIN_MANAGER), getEmployeeDashboard);
router.get('/attendance', authorize(...HR_ADMIN_MANAGER), getAttendanceDashboard);
router.get('/payroll', authorize(...HR_ADMIN_PAYROLL), getPayrollDashboard);
router.get('/recruitment', authorize('HR', 'ADMIN'), getRecruitmentDashboard);
router.get('/leave', authorize(...HR_ADMIN_MANAGER), getLeaveDashboard);
router.get('/performance', authorize(...HR_ADMIN_MANAGER), getPerformanceDashboard);
router.get('/asset', authorize('HR', 'ADMIN'), getAssetDashboard);

module.exports = router;
