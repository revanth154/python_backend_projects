const { LeaveRequest, LeaveBalance } = require('../../models/Leave');
const { success } = require('../../utils/responseHandler');

/**
 * GET /api/v1/dashboard/leave
 * Query params: department (optional), year (optional, defaults to current year)
 */
async function getLeaveDashboard(req, res) {
  const year = Number(req.query.year) || new Date().getFullYear();
  const match = {};
  if (req.query.department) match.department = req.query.department;

  const [pendingRequests, approvedLeaves, balances] = await Promise.all([
    LeaveRequest.countDocuments({ ...match, status: 'PENDING' }),
    LeaveRequest.countDocuments({ ...match, status: 'APPROVED' }),
    LeaveBalance.aggregate([
      { $match: { year } },
      {
        $group: {
          _id: null,
          totalCasualRemaining: { $sum: { $subtract: ['$entitlements.CASUAL', '$used.CASUAL'] } },
          totalSickRemaining: { $sum: { $subtract: ['$entitlements.SICK', '$used.SICK'] } },
          totalEarnedRemaining: { $sum: { $subtract: ['$entitlements.EARNED', '$used.EARNED'] } },
          employeesTracked: { $sum: 1 },
        },
      },
    ]),
  ]);

  const balanceSummary = balances[0] || {
    totalCasualRemaining: 0,
    totalSickRemaining: 0,
    totalEarnedRemaining: 0,
    employeesTracked: 0,
  };

  return success(res, {
    pendingRequests,
    approvedLeaves,
    leaveBalance: {
      casualRemaining: balanceSummary.totalCasualRemaining,
      sickRemaining: balanceSummary.totalSickRemaining,
      earnedRemaining: balanceSummary.totalEarnedRemaining,
      employeesTracked: balanceSummary.employeesTracked,
    },
    year,
  });
}

module.exports = { getLeaveDashboard };
