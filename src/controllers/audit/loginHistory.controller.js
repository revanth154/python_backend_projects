const LoginHistory = require('../../models/LoginHistory');
const { success } = require('../../utils/responseHandler');

/**
 * GET /api/v1/audit/login-history
 * Query params: user, event, from, to, page, limit
 */
async function listLoginHistory(req, res) {
  const { user, event, from, to, page = 1, limit = 25 } = req.query;

  const filter = {};
  if (user) filter.user = user;
  if (event) filter.event = event;
  if (from || to) {
    filter.createdAt = {};
    if (from) filter.createdAt.$gte = new Date(from);
    if (to) filter.createdAt.$lte = new Date(to);
  }

  const skip = (Number(page) - 1) * Number(limit);
  const [entries, total] = await Promise.all([
    LoginHistory.find(filter).sort({ createdAt: -1 }).skip(skip).limit(Number(limit)).populate('user', 'firstName lastName email').lean(),
    LoginHistory.countDocuments(filter),
  ]);

  return success(res, entries, { page: Number(page), limit: Number(limit), total, totalPages: Math.ceil(total / limit) });
}

/**
 * Called from the authentication flow (login/logout endpoints) to record
 * an event. Kept here so all LoginHistory writes go through one place.
 */
async function recordLoginEvent({ userId, event, ipAddress, userAgent, sessionId = null, reason = null }) {
  return LoginHistory.create({ user: userId, event, ipAddress, userAgent, sessionId, reason });
}

module.exports = { listLoginHistory, recordLoginEvent };
