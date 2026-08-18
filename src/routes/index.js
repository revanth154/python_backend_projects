const express = require('express');
const router = express.Router();

router.use('/dashboard', require('./dashboard.routes'));
router.use('/audit', require('./audit.routes'));
router.use('/reports', require('./report.routes'));

router.get('/health', (req, res) => res.json({ success: true, data: { status: 'UP', timestamp: new Date().toISOString() } }));

module.exports = router;
