const Employee = require('../../models/Employee');
const { success } = require('../../utils/responseHandler');

/**
 * GET /api/v1/dashboard/employee
 * Query params: from, to (ISO dates, optional) — window used for
 * "new joiners" and "resigned" counts. Defaults to the current month.
 */
async function getEmployeeDashboard(req, res) {
  const { from, to } = resolveDateRange(req.query);

  const [totalEmployees, activeEmployees, newJoiners, resignedEmployees, byDepartment] = await Promise.all([
    Employee.countDocuments({}),
    Employee.countDocuments({ status: 'ACTIVE' }),
    Employee.countDocuments({ dateOfJoining: { $gte: from, $lte: to } }),
    Employee.countDocuments({ dateOfResignation: { $gte: from, $lte: to } }),
    Employee.aggregate([
      { $group: { _id: '$department', count: { $sum: 1 } } },
      { $sort: { count: -1 } },
    ]),
  ]);

  return success(res, {
    totalEmployees,
    activeEmployees,
    newJoiners,
    resignedEmployees,
    byDepartment: byDepartment.map((d) => ({ department: d._id, count: d.count })),
    period: { from, to },
  });
}

function resolveDateRange(query) {
  const now = new Date();
  const defaultFrom = new Date(now.getFullYear(), now.getMonth(), 1);
  const defaultTo = new Date(now.getFullYear(), now.getMonth() + 1, 0, 23, 59, 59);
  return {
    from: query.from ? new Date(query.from) : defaultFrom,
    to: query.to ? new Date(query.to) : defaultTo,
  };
}

module.exports = { getEmployeeDashboard, resolveDateRange };
