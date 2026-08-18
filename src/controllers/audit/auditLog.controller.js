const AuditLog = require('../../models/AuditLog');
const { success } = require('../../utils/responseHandler');

/**
 * GET /api/v1/audit/logs
 * Query params: module, action, actor, from, to, page, limit
 * Restricted to HR/ADMIN roles (enforced at route level).
 */
async function listAuditLogs(req, res) {
  const { module: moduleName, action, actor, from, to, page = 1, limit = 25 } = req.query;

  const filter = {};
  if (moduleName) filter.module = moduleName;
  if (action) filter.action = action;
  if (actor) filter.actor = actor;
  if (from || to) {
    filter.createdAt = {};
    if (from) filter.createdAt.$gte = new Date(from);
    if (to) filter.createdAt.$lte = new Date(to);
  }

  const skip = (Number(page) - 1) * Number(limit);

  const [logs, total] = await Promise.all([
    AuditLog.find(filter)
      .sort({ createdAt: -1 })
      .skip(skip)
      .limit(Number(limit))
      .populate('actor', 'firstName lastName email')
      .lean(),
    AuditLog.countDocuments(filter),
  ]);

  return success(res, logs, { page: Number(page), limit: Number(limit), total, totalPages: Math.ceil(total / limit) });
}

/**
 * GET /api/v1/audit/logs/:id
 */
async function getAuditLogById(req, res) {
  const log = await AuditLog.findById(req.params.id).populate('actor', 'firstName lastName email').lean();
  if (!log) {
    return res.status(404).json({ success: false, error: { code: 'NOT_FOUND', message: 'Audit log not found.' } });
  }
  return success(res, log);
}

module.exports = { listAuditLogs, getAuditLogById };
