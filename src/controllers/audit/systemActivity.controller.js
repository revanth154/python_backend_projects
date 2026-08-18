const SystemActivity = require('../../models/SystemActivity');
const { success } = require('../../utils/responseHandler');

/**
 * GET /api/v1/audit/system-activity
 * Query params: eventType, severity, from, to, page, limit
 */
async function listSystemActivity(req, res) {
  const { eventType, severity, from, to, page = 1, limit = 25 } = req.query;

  const filter = {};
  if (eventType) filter.eventType = eventType;
  if (severity) filter.severity = severity;
  if (from || to) {
    filter.createdAt = {};
    if (from) filter.createdAt.$gte = new Date(from);
    if (to) filter.createdAt.$lte = new Date(to);
  }

  const skip = (Number(page) - 1) * Number(limit);
  const [events, total] = await Promise.all([
    SystemActivity.find(filter).sort({ createdAt: -1 }).skip(skip).limit(Number(limit)).lean(),
    SystemActivity.countDocuments(filter),
  ]);

  return success(res, events, { page: Number(page), limit: Number(limit), total, totalPages: Math.ceil(total / limit) });
}

module.exports = { listSystemActivity };
