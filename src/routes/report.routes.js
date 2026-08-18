const express = require('express');
const router = express.Router();

const { authenticate, authorize } = require('../middleware/auth');
const { getCompanyReport, getDepartmentReport, getExecutiveReport } = require('../controllers/reports/report.controller');

router.use(authenticate);

// format query param: json (default) | pdf | excel
router.get('/company', authorize('HR', 'ADMIN'), getCompanyReport);
router.get('/department/:department', authorize('HR', 'ADMIN', 'MANAGER'), getDepartmentReport);
router.get('/executive', authorize('ADMIN'), getExecutiveReport);

module.exports = router;
